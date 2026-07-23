import json
import logging
from datetime import date
from django.conf import settings
from google import genai

logger = logging.getLogger(__name__)


class GeminiPlanGenerator:
    """
    AI-powered study plan generator using Google Gemini/Gemma API.

    NOTE: This version uses pre-defined sub-topics from the database.
    The AI recommends which sub-topics to cover and calculates realistic
    study hours based on difficulty and complexity.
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

    def generate_plan(self, user_profile, plan, chapter_progress, backlog_items=None,
                       yesterday_summary=None, mood=None, adjusted_hours=None,
                       completed_tasks=None, completed_hours=0):
        """
        Generate a study plan using Gemini API.
        
        Args:
            user_profile: UserProfile instance
            plan: Plan instance
            chapter_progress: list of dicts with sub-topic level details (only pending chapters)
            backlog_items: list of backlog items
            yesterday_summary: summary of yesterday's plan
            mood: user's mood
            adjusted_hours: remaining hours to fill (total_hours - completed_hours)
            completed_tasks: list of completed tasks to preserve
            completed_hours: total hours already completed
        """
        prompt = self._build_prompt(
            user_profile, plan, chapter_progress,
            backlog_items or [], yesterday_summary, mood, adjusted_hours,
            completed_tasks, completed_hours
        )

        print("\n" + "=" * 80)
        print("PROMPT SENT TO GEMINI:")
        print("=" * 80)
        print(prompt)
        print("=" * 80 + "\n")

        if self.mock_mode or not self.model_available:
            print("Using mock response (API not available)")
            parsed_response = self._mock_response(plan, user_profile, completed_tasks, completed_hours)
        else:
            print("Calling Gemma API...")
            ai_response_text = self._call_gemma(prompt)
            parsed_response = self._parse_response(ai_response_text)
            if parsed_response is None:
                parsed_response = self._mock_response(plan, user_profile, completed_tasks, completed_hours)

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
                       yesterday_summary, mood, adjusted_hours, completed_tasks=None,
                       completed_hours=0):
        from users.models import Chapter, ChapterSubTopic
        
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
        remaining_hours = float(adjusted_hours if adjusted_hours is not None else (plan.total_study_hours or study_hours_base))
        practice_hours = round(remaining_hours * 0.3, 1)
        progress_lines = []
        for subj in chapter_progress:
            progress_lines.append(f"\n{subj['subject']}:")
            for ch in subj['chapters']:
                status = ch['status']
                chapter_obj = Chapter.objects.filter(
                    name=ch['name'], 
                    subject__name=subj['subject']
                ).first()
                
                subtopics_list = []
                if chapter_obj:
                    all_subtopics = ChapterSubTopic.objects.filter(
                        chapter=chapter_obj
                    ).order_by('order')
                    subtopics_list = [st.name for st in all_subtopics]
                
                if status == 'Completed':
                    progress_lines.append(f"  Ch{ch['order']}. {ch['name']} -- Completed")
                    if subtopics_list:
                        progress_lines.append(f"      Sub-topics: ✅ All completed")
                elif status == 'Partial':
                    covered = ch.get('covered_sub_topics') or []
                    pending = ch.get('pending_sub_topics') or []
                    if covered:
                        covered_str = ", ".join(covered[:5])
                        progress_lines.append(
                            f"  Ch{ch['order']}. {ch['name']} -- Partial. "
                            f"Already covered: {covered_str}. Pending: {', '.join(pending[:3]) if pending else 'None'}"
                        )
                    else:
                        progress_lines.append(
                            f"  Ch{ch['order']}. {ch['name']} -- Partial (some progress made)"
                        )
                    if subtopics_list:
                        progress_lines.append(f"      All sub-topics: {', '.join(subtopics_list[:6])}")
                        if len(subtopics_list) > 6:
                            progress_lines.append(f"      ... and {len(subtopics_list) - 6} more")
                else:
                    progress_lines.append(f"  Ch{ch['order']}. {ch['name']} -- Not Started")
                    if subtopics_list:
                        progress_lines.append(f"      Sub-topics: {', '.join(subtopics_list[:6])}")
                        if len(subtopics_list) > 6:
                            progress_lines.append(f"      ... and {len(subtopics_list) - 6} more")

        progress_table = "\n".join(progress_lines) if progress_lines else "No chapters recorded yet."

        completed_tasks_section = ""
        if completed_tasks and len(completed_tasks) > 0:
            completed_tasks_section = f"""
## ✅ COMPLETED TASKS (Preserved from previous plan)
You have already completed {len(completed_tasks)} task(s) totaling {completed_hours:.1f} hours.
These tasks are DONE and should NOT be repeated in today's plan.

Completed tasks:
"""
            for task in completed_tasks[:5]:
                completed_tasks_section += f"  - {task.title} ({task.subject}, {float(task.estimated_hours)}h)\n"
            if len(completed_tasks) > 5:
                completed_tasks_section += f"  ... and {len(completed_tasks) - 5} more\n"
            
            completed_tasks_section += f"""
⚠️ IMPORTANT: 
- Do NOT include these completed tasks in the new plan.
- Generate tasks ONLY for the remaining {remaining_hours:.1f} hours.
- The total hours for new tasks must be approximately {remaining_hours:.1f} hours.
"""

        if backlog_items:
            backlog_lines = []
            for b in backlog_items[:8]:
                reason = f" -- reason: {b['reason']}" if b.get('reason') else ""
                backlog_lines.append(f"  - {b['subject']}: {b['chapter']} (priority: {b['priority']}){reason}")
            if len(backlog_items) > 8:
                backlog_lines.append(f"  ... and {len(backlog_items) - 8} more")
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
            for t in y_tasks[:5]:
                mark = "done" if t.get('completed') else "NOT done"
                yesterday_lines.append(f"  - {t['subject']} / {t['chapter']}: {t['title']} ({t['hours']}h) -- {mark}")
            if len(y_tasks) > 5:
                yesterday_lines.append(f"  ... and {len(y_tasks) - 5} more")
            if incomplete:
                yesterday_lines.append(
                    f"\n{len(incomplete)} task(s) from yesterday are unfinished and MUST be carried over."
                )
            yesterday_block = "\n".join(yesterday_lines)
        else:
            yesterday_block = "No plan was recorded for yesterday."

        days_remaining_str = f"{days_remaining} days" if days_remaining is not None else "an unspecified number of days"

        narrative = f"""I am {user_name}, a {academic_status} student preparing for {exam_name}. I am {coaching_line}. I have decided to study {study_hours_base} hours every day, and my exam has {days_remaining_str} left.

I have already completed {completed_hours:.1f} hours of study today. I need to generate tasks for the remaining {remaining_hours:.1f} hours.

{completed_tasks_section}

Here are my pending chapters (only chapters with incomplete sub-topics are shown):
{progress_table}

Here are my current backlog items (topics I fell behind on and still owe myself):
{backlog_table}

{yesterday_block}

Today I am feeling {mood_display}, with an energy level of {energy_level}/5. Based on this, my remaining study hours for today are {remaining_hours} hours (of which about {practice_hours} hours should be practice, not just reading or watching).

I want to go chapter-wise and study as deeply as the {days_remaining_str} remaining allow. For every "Not Started" or "Partial" chapter, start from the fundamentals -- do not assume prior knowledge I haven't demonstrated. For "Partial" chapters, continue exactly from where I left off using the sub-topics already covered above; do not repeat them and do not skip ahead past what's unfinished.
"""

        strict_rules = f"""
## STRICT RULES (must follow -- these override soft preferences below)
1. CONTINUITY: For any chapter marked "Partial" above, the next task for that chapter must resume from the sub-topic immediately after the last one listed as covered. Never restart a partial chapter from its introduction, and never re-list an already-covered sub-topic as a new task.
2. SEQUENCING: Within a subject, do not introduce a new "Not Started" chapter with a LEARN task while an earlier-numbered chapter in that subject is still "Not Started" or "Partial", unless that earlier chapter is already deprioritized as a backlog item.
3. CARRY-OVER: Any task marked "NOT done" from yesterday must appear in today's plan again (same chapter/sub-topic), unless it now conflicts with a higher-priority backlog item -- in that case explain the trade-off in "mood_note".
4. DEPTH: Every LEARN or REVISE task must list at least 3 concrete sub_topics from the list provided above. Use the exact sub-topic names from the chapter's sub-topic list.
5. BACKLOG PRIORITY: If backlog items exist, include at least one task addressing the highest-priority backlog item today, unless total_hours doesn't allow it -- then explain the trade-off in "mood_note".
6. TIME REALISM: Calculate realistic study hours for each task based on the difficulty level and complexity of the sub-topics. Use these guidelines:
   - EASY topics (basic concepts, definitions): 0.3 - 0.5 hours (18-30 minutes)
   - MEDIUM topics (moderate complexity, formula-based): 0.7 - 1.0 hours (42-60 minutes)
   - HARD topics (complex concepts, multiple sub-parts): 1.2 - 1.8 hours (72-108 minutes)
   - PRACTICE sessions (problem solving, PYQs): 1.0 - 1.5 hours (60-90 minutes)
   - REVISE sessions (review of completed topics): 0.5 - 0.8 hours (30-48 minutes)
   - REVIEW sessions (quick recap): 0.3 - 0.5 hours (18-30 minutes)
7. Total hours across all tasks must sum to approximately {remaining_hours} (+/- 0.2).

## GUIDANCE
- Tasks should be 30-90 minutes each; insert a 10-minute break after every 2 tasks.
- Energy level {energy_level}/5 -> {'push harder / harder difficulty' if energy_level >= 4 else 'moderate pace' if energy_level >= 3 else 'lighter pace, more encouragement'}.
- Prefer finishing an in-progress chapter over starting a new one, all else equal.
- For each task, use the sub-topics from the list provided above. Do not invent new sub-topics.

## RESPONSE FORMAT (JSON ONLY -- no markdown, no prose before/after)
{{
    "plan_name": "Study Plan - {date.today().strftime('%b %d, %Y')}",
    "mood_note": "Brief note on how the plan adapts to today's mood/energy, and any backlog/carry-over trade-offs made",
    "tasks": [
        {{
            "title": "Clear, specific task title naming the exact chapter",
            "description": "What to study, and which materials to use. Include estimated time breakdown if multiple sub-topics.",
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
    "total_hours": {remaining_hours},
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

    def _mock_response(self, plan, user_profile, completed_tasks=None, completed_hours=0):
        total_hours = float(plan.total_study_hours) if plan and plan.total_study_hours else 4.0
        remaining_hours = total_hours - completed_hours
        
        if remaining_hours <= 0.1:
            return {
                'plan_name': f"Study Plan - {date.today().strftime('%b %d, %Y')}",
                'mood_note': "All tasks are already completed! 🎉",
                'tasks': [],
                'total_hours': 0,
                'breakdown': {
                    'subject_breakdown': {},
                    'study_tips': ['All tasks completed! Take a break! 🎉'],
                    'break_schedule': 'No more study needed today!'
                }
            }
        
        mood = plan.mood_at_creation if plan else "NEUTRAL"
        exam = user_profile.target_examination if user_profile else 'jee_2027'
        
        if 'neet' in (exam or '').lower():
            subjects = ['Biology', 'Chemistry', 'Physics']
        else:
            subjects = ['Mathematics', 'Physics', 'Chemistry']

        difficulty_hours = {
            'EASY': 0.4,
            'MEDIUM': 0.8,
            'HARD': 1.4,
        }
        
        tasks = []
        hours_remaining = remaining_hours
        
        task_num = len(completed_tasks) + 1 if completed_tasks else 1
        while hours_remaining > 0.3 and task_num <= 8:
            subject = subjects[(task_num - 1) % len(subjects)]
            
            if task_num % 3 == 0:
                difficulty = 'HARD'
            elif task_num % 2 == 0:
                difficulty = 'MEDIUM'
            else:
                difficulty = 'EASY'
            
            hours = min(difficulty_hours[difficulty], hours_remaining)
            
            tasks.append({
                'title': f"Study {subject} - Chapter {task_num}",
                'description': f"Study {subject} from NCERT and reference books. Complete practice problems.",
                'subject': subject,
                'chapter': f"Chapter {task_num}",
                'sub_topics': [f"Topic {task_num}.1", f"Topic {task_num}.2", f"Topic {task_num}.3"],
                'hours': round(hours, 1),
                'difficulty': difficulty,
                'priority': 'HIGH' if task_num < 3 else 'MEDIUM',
                'type': 'LEARN' if task_num % 2 == 0 else 'PRACTICE',
                'is_carry_over': False,
                'is_backlog': False,
            })
            
            hours_remaining -= hours
            task_num += 1
        
        if hours_remaining > 0.3:
            tasks.append({
                'title': "Comprehensive Review",
                'description': "Review all topics studied today. Solve 5 mixed practice problems.",
                'subject': subjects[0],
                'chapter': "Review Session",
                'sub_topics': ["Mixed Problems", "Concept Review"],
                'hours': round(hours_remaining, 1),
                'difficulty': 'MEDIUM',
                'priority': 'LOW',
                'type': 'REVIEW',
                'is_carry_over': False,
                'is_backlog': False,
            })

        subject_breakdown = {}
        for task in tasks:
            subject_breakdown[task['subject']] = subject_breakdown.get(task['subject'], 0) + task['hours']

        actual_total = sum(task['hours'] for task in tasks)

        return {
            'plan_name': f"Study Plan - {date.today().strftime('%b %d, %Y')}",
            'mood_note': f"Plan adjusted for {mood} mood. Tasks distributed across subjects with realistic time allocation.",
            'tasks': tasks,
            'total_hours': actual_total,
            'breakdown': {
                'subject_breakdown': subject_breakdown,
                'study_tips': [
                    'Take a 10-minute break after every 2 tasks',
                    'Stay hydrated during study sessions',
                    'Review what you studied before sleeping',
                    'Use the Pomodoro technique for better focus'
                ],
                'break_schedule': 'Study 45-60min → Break 10min → Study 45-60min → Break 10min → Study 30min',
            }
        }