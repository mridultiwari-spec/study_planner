# users/services/gemini_service.py

import json
import logging
from datetime import date
from django.conf import settings
from google import genai

logger = logging.getLogger(__name__)


class GeminiPlanGenerator:
    """
    AI-powered study plan generator using Google Gemini/Gemma API.

    Prompt design notes
    --------------------
    The LLM has no memory between calls, so every fact it needs to make a good
    decision must be baked into THIS prompt, every time:
      - exactly which chapters are done / partial / not started, in syllabus order
      - for PARTIAL chapters, exactly which sub-topics were already covered
        (pulled from Plan.ai_response history, since Task only stores free text)
      - real backlog items (from the Backlog model, not a stub)
      - yesterday's plan + which of its tasks were left incomplete
    The prompt is written in first person ("I am ...") per product requirement,
    but every field is still real, structured data - not vibes.
    """
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.mock_mode = getattr(settings, 'AI_MOCK_MODE', False)
        self.model_name = getattr(settings, 'GEMINI_MODEL_NAME', 'gemma-4-31b-it')

        if not self.mock_mode and self.api_key:
            try:
                self.client = genai.Client(api_key=self.api_key)
                self.model_available = True
                logger.info("Gemini API client initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Gemini client: {e}")
                self.client = None
                self.model_available = False
                self.mock_mode = True
        else:
            self.client = None
            self.model_available = False
            if not self.mock_mode:
                logger.warning("No Gemini API key found. Using mock mode.")

    # ------------------------------------------------------------------
    # PUBLIC ENTRY POINT
    # ------------------------------------------------------------------

    def generate_plan(self, user_profile, plan, chapter_progress, backlog_items=None,
                       yesterday_summary=None, mood=None, adjusted_hours=None):
        """
        chapter_progress: list of dicts, one per subject, from the views-side helper:
            [{'subject': 'Physics', 'chapters': [
                {'name': 'Kinematics', 'order': 2, 'status': 'Partial',
                 'covered_sub_topics': ['Projectile motion', 'Relative velocity']},
                ...
            ]}, ...]
        backlog_items: list of dicts from the real Backlog model:
            [{'subject':.., 'chapter':.., 'priority':.., 'reason':..}, ...]
        yesterday_summary: dict or None:
            {'plan_name':.., 'total_hours':.., 'tasks': [
                {'title':.., 'subject':.., 'chapter':.., 'hours':.., 'completed': bool}
            ]}
        """
        prompt = self._build_prompt(
            user_profile, plan, chapter_progress,
            backlog_items or [], yesterday_summary, mood, adjusted_hours
        )

        print("\n" + "=" * 80)
        print("PROMPT SENT TO GEMINI:")
        print("=" * 80)
        print(prompt)
        print("=" * 80 + "\n")

        if self.mock_mode or not self.model_available:
            print("Using mock response (API not available)")
            parsed_response = self._mock_response(plan, user_profile)
        else:
            print("Calling Gemma API...")
            ai_response_text = self._call_gemma(prompt)
            parsed_response = self._parse_response(ai_response_text)
            if parsed_response is None:
                parsed_response = self._mock_response(plan, user_profile)

        print("\n" + "=" * 80)
        print("PARSED RESPONSE:")
        print("=" * 80)
        print(json.dumps(parsed_response, indent=2))
        print("=" * 80 + "\n")

        return parsed_response

    def _call_gemma(self, prompt):
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
            )
            return response.text
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            return None

    def _build_prompt(self, user_profile, plan, chapter_progress, backlog_items,
                       yesterday_summary, mood, adjusted_hours):
        user_name = user_profile.full_name or "Student"
        academic_status = user_profile.get_academic_status_display()
        exam_name = user_profile.get_target_examination_display()
        study_hours_base = float(user_profile.study_hours or 4.0)

        coaching_line = "self-study, no coaching institute"
        if user_profile.has_coaching:
            batch = user_profile.get_coaching_batch_display() if user_profile.coaching_batch else "an unspecified batch"
            coaching_line = f"a student at {user_profile.get_coaching_name_display()}, attending {batch}"

        today = date.today()
        exam_date = user_profile.expected_exam_date
        days_remaining = max(0, (exam_date - today).days) if exam_date else None

        mood_display = (mood or plan.mood_at_creation or "NEUTRAL").title()
        energy_level = plan.energy_level or 3
        final_hours = float(adjusted_hours if adjusted_hours is not None else (plan.total_study_hours or study_hours_base))
        practice_hours = round(final_hours * 0.3, 1)

        progress_lines = []
        for subj in chapter_progress:
            progress_lines.append(f"\n{subj['subject']}:")
            for ch in subj['chapters']:
                status = ch['status']
                if status == 'Completed':
                    progress_lines.append(f"  Ch{ch['order']}. {ch['name']} -- Completed")
                elif status == 'Partial':
                    covered = ch.get('covered_sub_topics') or []
                    if covered:
                        covered_str = ", ".join(covered[:8])
                        progress_lines.append(
                            f"  Ch{ch['order']}. {ch['name']} -- Partial. "
                            f"Already covered: {covered_str}. Continue from the next uncovered sub-topic, do not repeat these."
                        )
                    else:
                        progress_lines.append(
                            f"  Ch{ch['order']}. {ch['name']} -- Partial (some progress made, exact sub-topics not recorded; "
                            f"do a brief 5-minute recap before continuing, don't re-teach from zero)."
                        )
                else:
                    progress_lines.append(f"  Ch{ch['order']}. {ch['name']} -- Not Started")

        progress_table = "\n".join(progress_lines) if progress_lines else "No chapters recorded yet."

        if backlog_items:
            backlog_lines = []
            for b in backlog_items[:8]:
                reason = f" -- reason: {b['reason']}" if b.get('reason') else ""
                backlog_lines.append(f"  - {b['subject']}: {b['chapter']} (priority: {b['priority']}){reason}")
            if len(backlog_items) > 8:
                backlog_lines.append(f"  ... and {len(backlog_items) - 8} more backlog items")
            backlog_table = "\n".join(backlog_lines)
        else:
            backlog_table = "  No open backlog items."

        if yesterday_summary and yesterday_summary.get('tasks'):
            y_tasks = yesterday_summary['tasks']
            incomplete = [t for t in y_tasks if not t.get('completed')]
            yesterday_lines = [
                f"Yesterday's plan: \"{yesterday_summary.get('plan_name', 'Untitled Plan')}\" "
                f"({yesterday_summary.get('total_hours', 0)}h planned)"
            ]
            for t in y_tasks:
                mark = "done" if t.get('completed') else "NOT done"
                yesterday_lines.append(f"  - {t['subject']} / {t['chapter']}: {t['title']} ({t['hours']}h) -- {mark}")
            if incomplete:
                yesterday_lines.append(
                    f"\n{len(incomplete)} task(s) from yesterday are unfinished and MUST be carried over "
                    f"into today's plan (either completed or explicitly rescheduled with a stated reason)."
                )
            yesterday_block = "\n".join(yesterday_lines)
        else:
            yesterday_block = "No plan was recorded for yesterday (fresh start or first day)."

        days_remaining_str = f"{days_remaining} days" if days_remaining is not None else "an unspecified number of days"

        narrative = f"""I am {user_name}, a {academic_status} student preparing for {exam_name}. I am {coaching_line}. I have decided to study {study_hours_base} hours every day, and my exam has {days_remaining_str} left.

Here is my current chapter-wise progress across all subjects, in syllabus order:
{progress_table}

Here are my current backlog items (topics I fell behind on and still owe myself):
{backlog_table}

{yesterday_block}

Today I am feeling {mood_display}, with an energy level of {energy_level}/5. Based on this, my study hours for today have been adjusted to {final_hours} hours (of which about {practice_hours} hours should be practice, not just reading or watching).

I want to go chapter-wise and study as deeply as the {days_remaining_str} remaining allow. For every "Not Started" or "Partial" chapter, start from the fundamentals -- do not assume prior knowledge I haven't demonstrated. For "Partial" chapters, continue exactly from where I left off using the sub-topics already covered above; do not repeat them and do not skip ahead past what's unfinished.
"""

        strict_rules = f"""
## STRICT RULES (must follow -- these override soft preferences below)
1. CONTINUITY: For any chapter marked "Partial" above, the next task for that chapter must resume from the sub-topic immediately after the last one listed as covered. Never restart a partial chapter from its introduction, and never re-list an already-covered sub-topic as a new task.
2. SEQUENCING: Within a subject, do not introduce a new "Not Started" chapter with a LEARN task while an earlier-numbered chapter in that subject is still "Not Started" or "Partial", unless that earlier chapter is already deprioritized as a backlog item.
3. CARRY-OVER: Any task marked "NOT done" from yesterday must appear in today's plan again (same chapter/sub-topic), unless it now conflicts with a higher-priority backlog item -- in that case explain the trade-off in "mood_note".
4. DEPTH: Every LEARN or REVISE task must list at least 3 concrete sub_topics -- real concepts within that chapter, not generic labels like "Basics" or "Introduction".
5. BACKLOG PRIORITY: If backlog items exist, include at least one task addressing the highest-priority backlog item today, unless total_hours doesn't allow it -- then explain the trade-off in "mood_note".
6. TIME REALISM: Every task's "hours" must be an achievable estimate for its stated sub_topics given {final_hours} total hours today -- do not compress unrelated sub-topics into an unrealistically short task just to fit the schedule.
7. Total hours across all tasks must sum to approximately {final_hours} (+/- 0.2).

## GUIDANCE
- Tasks should be 30-90 minutes each; insert a 10-minute break after every 2 tasks.
- Energy level {energy_level}/5 -> {'push harder / harder difficulty' if energy_level >= 4 else 'moderate pace' if energy_level >= 3 else 'lighter pace, more encouragement'}.
- Prefer finishing an in-progress chapter over starting a new one, all else equal.

## RESPONSE FORMAT (JSON ONLY -- no markdown, no prose before/after)
{{
    "plan_name": "Study Plan - {date.today().strftime('%b %d, %Y')}",
    "mood_note": "Brief note on how the plan adapts to today's mood/energy, and any backlog/carry-over trade-offs made",
    "tasks": [
        {{
            "title": "Clear, specific task title naming the exact chapter",
            "description": "What to study, and which materials to use",
            "subject": "Subject name",
            "chapter": "Exact chapter name matching the progress table above",
            "sub_topics": ["Concrete sub-topic 1", "Concrete sub-topic 2", "Concrete sub-topic 3"],
            "hours": 1.0,
            "difficulty": "EASY|MEDIUM|HARD",
            "priority": "HIGH|MEDIUM|LOW",
            "type": "LEARN|PRACTICE|REVISE|REVIEW",
            "is_carry_over": false,
            "is_backlog": false
        }}
    ],
    "total_hours": {final_hours},
    "breakdown": {{
        "subject_breakdown": {{"Mathematics": 2.0, "Physics": 2.0, "Chemistry": 1.0}},
        "study_tips": ["Tip 1", "Tip 2", "Tip 3"],
        "break_schedule": "Recommended break timing"
    }}
}}
"""

        return narrative + strict_rules

    def _parse_response(self, response_text):
        if not response_text:
            return None
        try:
            text = str(response_text).strip()
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()
            data = json.loads(text)
            if not data.get('tasks'):
                raise ValueError("No tasks in response")
            return data
        except Exception as e:
            logger.error(f"Parse error: {e}")
            return None

    def _mock_response(self, plan, user_profile):
        total_hours = float(plan.total_study_hours) if plan and plan.total_study_hours else 4.0
        mood = plan.mood_at_creation if plan else "NEUTRAL"
        exam = user_profile.target_examination if user_profile else 'jee_2027'
        subjects = ['Biology', 'Chemistry', 'Physics'] if 'neet' in (exam or '').lower() else ['Mathematics', 'Physics', 'Chemistry']

        tasks = []
        num_tasks = max(1, int(total_hours))
        for i in range(num_tasks):
            subject = subjects[i % len(subjects)]
            tasks.append({
                'title': f"Study {subject} - Chapter {i + 1}",
                'description': f"Study {subject}, next pending chapter.",
                'subject': subject,
                'chapter': f"Chapter {i + 1}",
                'sub_topics': [f"Topic {i + 1}.1", f"Topic {i + 1}.2", f"Topic {i + 1}.3"],
                'hours': 1.0,
                'difficulty': 'MEDIUM',
                'priority': 'HIGH' if i < 2 else 'MEDIUM',
                'type': 'LEARN',
                'is_carry_over': False,
                'is_backlog': False,
            })

        return {
            'plan_name': f"Study Plan - {date.today().strftime('%b %d, %Y')}",
            'mood_note': f"Mock plan for {mood} mood.",
            'tasks': tasks,
            'total_hours': total_hours,
            'breakdown': {
                'subject_breakdown': {s: round(total_hours / len(subjects), 1) for s in subjects},
                'study_tips': ['Take breaks', 'Stay hydrated', 'Review before sleeping'],
                'break_schedule': 'Study 60min -> Break 10min',
            }
        }