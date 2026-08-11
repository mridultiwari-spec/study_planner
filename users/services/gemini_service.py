import json
import logging
from datetime import date
from django.conf import settings
from google import genai

logger = logging.getLogger(__name__)


class GeminiPlanGenerator:
    """
    AI-powered study plan generator using Google Gemini/Gemma API.

    This version treats the AI as a GOAL-ORIENTED GUIDE, not a task filler:
    every prompt is framed around "will this student finish the entire
    syllabus, across every subject, before their exam" -- not just "fill
    N hours today". It uses pre-defined sub-topics from the database so
    the AI recommends which sub-topics to cover and calculates realistic
    study hours based on difficulty and complexity.

    Backward compatible: `syllabus_forecast` and `subject_stats` are
    optional. Pass them (from users/views.py's get_syllabus_forecast()
    and get_subject_wise_stats()) for exact, syllabus-wide percentages.
    Without them, the service still computes an honest (if partial)
    per-subject snapshot from whatever `chapter_progress` it's given.

    Regeneration: pass `regeneration_reason` (from the dashboard's
    regenerate modal) as {'type': 'TOO_HEAVY'|'TOO_LIGHT'|'WRONG_SUBJECTS'
    |'FRESH_TAKE'|'GENERAL', 'note': '<optional free text>'} to make the
    new plan actually respond to *why* the student rejected the last one,
    instead of just re-running the same generation.

    SPACED-REPETITION REVISIONS: `has_scheduled_revisions` should be set
    True whenever users/views.py:_execute_plan_generation() has already
    built and deducted hours for spaced-repetition revision tasks
    (Day+1/+3/+7/+14/+30 recall checks for completed chapters - see
    users/models.py:ChapterRevision). Those tasks are built deterministically
    server-side and are NOT something Gemini plans. Passing True here does
    two things: (1) it adds a short note to the prompt so Gemini doesn't
    try to invent its own "revision"/"recap" tasks and duplicate them,
    and (2) it tells `_enforce_subject_diversity` to skip its own
    synthetic "REVISE: Quick Recap" fallback task, since a real revision
    is already covering that need today.
    """
    REGEN_REASON_GUIDANCE = {
        'TOO_HEAVY': "The student regenerated because the previous plan felt too heavy. Reduce density: fewer tasks, lean toward EASY/MEDIUM difficulty and the LOWER end of the TIME REALISM ranges below. Keep total hours the same, just make it more executable.",
        'TOO_LIGHT': "The student regenerated because the previous plan felt too light. Increase depth: lean toward HARD difficulty and the UPPER end of the TIME REALISM ranges below, add more sub-topics per task, avoid padding with REVIEW tasks.",
        'WRONG_SUBJECTS': "The student regenerated because today's subject mix felt wrong. Deliberately choose a different subject combination than usual -- prioritize whichever subject(s) have had the least recent attention, and avoid whatever subject mix a default plan would likely repeat.",
        'FRESH_TAKE': "The student just wants a different take on today, same overall hours. Vary task order, task types (mix LEARN/PRACTICE/REVISE differently), and specific chapters/sub-topics chosen, while still respecting the continuity rules below.",
    }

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
                       completed_tasks=None, completed_hours=0,
                       syllabus_forecast=None, subject_stats=None,
                       regeneration_reason=None, has_scheduled_revisions=False,
                       recovery_week_active=False):
        """
        Generate a study plan using Gemini API.

        Args:
            user_profile: UserProfile instance
            plan: Plan instance
            chapter_progress: list of dicts with sub-topic level details (only pending chapters)
            backlog_items: list of backlog items
            yesterday_summary: dict with yesterday's plan + tasks (see users/views.py:_get_yesterday_summary)
            mood: user's mood
            adjusted_hours: remaining hours to fill (total_hours - completed_hours),
                already net of any spaced-repetition revision hours if
                has_scheduled_revisions is True - Gemini only ever plans
                the leftover budget, never the revisions themselves.
            completed_tasks: list of completed tasks to preserve
            completed_hours: total hours already completed
            syllabus_forecast: OPTIONAL dict from get_syllabus_forecast() -- exact
                pace/ETA numbers. If omitted, the prompt still works but without
                a precise "will you finish in time" projection.
            subject_stats: OPTIONAL list from get_subject_wise_stats() -- exact
                per-subject completion %. If omitted, a rough per-subject
                workload snapshot is derived from chapter_progress instead.
            regeneration_reason: OPTIONAL dict {'type': ..., 'note': ...} --
                why the student asked for a new plan. See REGEN_REASON_GUIDANCE.
            has_scheduled_revisions: OPTIONAL bool - True when the caller has
                already built deterministic spaced-repetition revision tasks
                for today (see class docstring). Defaults False so existing
                callers behave exactly as before.
        """
        subject_snapshot = self._compute_subject_snapshot(chapter_progress, subject_stats)
        yesterday_subjects = self._extract_yesterday_subjects(yesterday_summary)

        prompt = self._build_prompt(
            user_profile, plan, chapter_progress,
            backlog_items or [], yesterday_summary, mood, adjusted_hours,
            completed_tasks, completed_hours, syllabus_forecast,
            subject_snapshot, yesterday_subjects, regeneration_reason,
            has_scheduled_revisions, recovery_week_active,
        )

        print("\n" + "=" * 80)
        print("PROMPT SENT TO GEMINI:")
        print("=" * 80)
        print(prompt)
        print("=" * 80 + "\n")

        if self.mock_mode or not self.model_available:
            print("Using mock response (API not available)")
            parsed_response = self._mock_response(
                plan, user_profile, chapter_progress, completed_tasks,
                completed_hours, subject_snapshot, yesterday_subjects,
                regeneration_reason
            )
        else:
            print("Calling Gemma API...")
            ai_response_text = self._call_gemma(prompt)
            parsed_response = self._parse_response(ai_response_text)
            if parsed_response is None:
                parsed_response = self._mock_response(
                    plan, user_profile, chapter_progress, completed_tasks,
                    completed_hours, subject_snapshot, yesterday_subjects,
                    regeneration_reason
                )

        parsed_response = self._enforce_subject_diversity(
            parsed_response, subject_snapshot, yesterday_subjects, adjusted_hours,
            has_scheduled_revisions,
        )

        print("\n" + "=" * 80)
        print("PARSED RESPONSE:")
        print("=" * 80)
        print(json.dumps(parsed_response, indent=2))
        print("=" * 80 + "\n")

        return parsed_response

    def generate_revision_quiz(self, chapter_name, subject_name, exam_type, subtopic_names):
        """
        Generates 5 MCQ (4-option) recall-check questions for a single
        chapter, tailored to the student's target exam (JEE/NEET).

        Called from myapp/views.py:_execute_revision_quiz_generation, on
        a background thread - same pattern as generate_plan() being
        called from users/views.py:_execute_plan_generation.

        Returns a list of up to 5 dicts:
            [{ 'question': str, 'option_a': str, 'option_b': str,
               'option_c': str, 'option_d': str,
               'correct_option': 'A'|'B'|'C'|'D', 'explanation': str }, ...]
        """
        prompt = self._build_quiz_prompt(chapter_name, subject_name, exam_type, subtopic_names)

        print("\n" + "=" * 80)
        print("REVISION QUIZ PROMPT SENT TO GEMINI:")
        print("=" * 80)
        print(prompt)
        print("=" * 80 + "\n")

        if self.mock_mode or not self.model_available:
            print("Using mock quiz response (API not available)")
            return self._mock_quiz_response(chapter_name, subtopic_names)

        response_text = self._call_gemma(prompt)
        questions = self._parse_quiz_response(response_text)

        if not questions:
            print("Quiz parse failed, falling back to mock quiz")
            return self._mock_quiz_response(chapter_name, subtopic_names)

        print("\n" + "=" * 80)
        print("PARSED QUIZ RESPONSE:")
        print("=" * 80)
        print(json.dumps(questions, indent=2))
        print("=" * 80 + "\n")

        return questions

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

    
   
    def _compute_subject_snapshot(self, chapter_progress, subject_stats=None):
        """
        Returns a list of dicts, one per subject, used to reason about
        which subjects are furthest behind:
            {subject, pending_chapters, pending_sub_topics, completed_pct}

        If `subject_stats` (exact, syllabus-wide) is supplied, completed_pct
        is accurate. Otherwise it's None -- the caller must not claim a
        precise percentage it doesn't have, only pending-workload counts.
        """
        exact_pct_map = {}
        if subject_stats:
            for s in subject_stats:
                exact_pct_map[s['subject']] = s.get('percentage')

        snapshot = []
        for subj in (chapter_progress or []):
            pending_chapters = len(subj['chapters'])
            pending_sub_topics = sum(
                len(ch.get('pending_sub_topics', [])) for ch in subj['chapters']
            )
            snapshot.append({
                'subject': subj['subject'],
                'pending_chapters': pending_chapters,
                'pending_sub_topics': pending_sub_topics,
                'completed_pct': exact_pct_map.get(subj['subject']),
            })

        if subject_stats:
            known_subjects = {s['subject'] for s in snapshot}
            for s in subject_stats:
                if s['subject'] not in known_subjects:
                    snapshot.append({
                        'subject': s['subject'],
                        'pending_chapters': 0,
                        'pending_sub_topics': 0,
                        'completed_pct': s.get('percentage'),
                    })

        return snapshot

    def _extract_yesterday_subjects(self, yesterday_summary):
        if not yesterday_summary or not yesterday_summary.get('tasks'):
            return set()
        return {t.get('subject') for t in yesterday_summary['tasks'] if t.get('subject')}

    def _weakest_subject(self, subject_snapshot, exclude=None):
        """
        Picks the subject with the most pending work (highest pending
        sub-topic count if we don't have exact %, else lowest completion %).
        Used to decide which subject most needs attention today.
        """
        exclude = exclude or set()
        candidates = [s for s in subject_snapshot if s['subject'] not in exclude and s['pending_sub_topics'] > 0]
        if not candidates:
            candidates = [s for s in subject_snapshot if s['subject'] not in exclude]
        if not candidates:
            return None

        has_pct = any(c['completed_pct'] is not None for c in candidates)
        if has_pct:
            candidates.sort(key=lambda c: (c['completed_pct'] if c['completed_pct'] is not None else 100))
        else:
            candidates.sort(key=lambda c: -c['pending_sub_topics'])
        return candidates[0]['subject']

    def _build_prompt(self, user_profile, plan, chapter_progress, backlog_items,
                       yesterday_summary, mood, adjusted_hours, completed_tasks,
                       completed_hours, syllabus_forecast, subject_snapshot,
                       yesterday_subjects, regeneration_reason=None,
                       has_scheduled_revisions=False, recovery_week_active=False):
        """
        Build the prompt for Gemini API. Framed around one goal: the
        student finishes the WHOLE syllabus, across every subject, before
        their exam -- today's tasks are one step in that plan, not an
        isolated to-do list.
        """
        exam_type = user_profile.get_target_examination_display() if user_profile.target_examination else "JEE"
        coaching_name = user_profile.get_coaching_name_display() if user_profile.has_coaching else "No coaching"
        batch = user_profile.get_coaching_batch_display() if user_profile.coaching_batch else "N/A"

        days_left = 0
        if user_profile.expected_exam_date:
            days_left = (user_profile.expected_exam_date - date.today()).days
            if days_left < 0:
                days_left = 0

        all_subjects = [s['subject'] for s in subject_snapshot]
        has_maths = any('math' in s.lower() for s in all_subjects)
        maths_subject_name = next((s for s in all_subjects if 'math' in s.lower()), "Mathematics")

        
        prompt = f"""You are acting as {user_profile.user.get_full_name() or user_profile.user.email}'s personal exam-prep GUIDE. Your job is not to fill today's hours -- it's to make sure this student finishes the ENTIRE {exam_type} syllabus, across ALL subjects, before their exam. Every plan you generate is one step toward that finish line, so it must never let the student tunnel-vision into a single subject while others stall.

Student: {user_profile.get_academic_status_display()} | Coaching: {coaching_name} ({batch}) | Daily target: {user_profile.study_hours}h | Days left to exam: {days_left}
"""

        
        if syllabus_forecast:
            f = syllabus_forecast
            prompt += f"\nSYLLABUS PACE: {f.get('completed_subtopics', 0)}/{f.get('total_subtopics', 0)} sub-topics done overall. "
            if f.get('daily_pace') is not None:
                prompt += f"Current pace: ~{f['daily_pace']} sub-topics/day. "
            if f.get('projected_days_needed') is not None:
                prompt += f"At this pace, finishing needs ~{f['projected_days_needed']} more days. "
            if f.get('completion_chance_percent') is not None:
                prompt += f"On-track score: {f['completion_chance_percent']}%. "
            prompt += f"Status: {f.get('status_label', 'n/a')}.\n"
            if f.get('completion_chance_percent') is not None and f['completion_chance_percent'] < 70:
                prompt += "This student is BEHIND schedule -- today's plan should lean toward higher-priority, higher-weightage chapters and tighten review time.\n"

        
        if subject_snapshot:
            prompt += "\nSUBJECT SNAPSHOT (do not let any of these stall):\n"
            for s in subject_snapshot:
                if s['completed_pct'] is not None:
                    prompt += f"- {s['subject']}: {s['completed_pct']}% complete, {s['pending_chapters']} chapters / {s['pending_sub_topics']} sub-topics still pending\n"
                else:
                    prompt += f"- {s['subject']}: {s['pending_chapters']} chapters / {s['pending_sub_topics']} sub-topics still pending\n"

        if yesterday_subjects:
            prompt += f"\nSubjects covered yesterday: {', '.join(sorted(yesterday_subjects))}. Today, make sure at least one subject NOT in that list gets real attention -- don't let the plan repeat the same subject two days straight unless everything else is genuinely caught up.\n"

        
        prompt += f"\nAlready studied today: {completed_hours:.1f}h. Generate tasks for the remaining {adjusted_hours:.1f}h.\n"

        if has_scheduled_revisions:
            prompt += (
                "\nNote: spaced-repetition revision tasks for previously completed "
                "chapters are scheduled separately and their hours are already "
                "deducted from the budget above -- do NOT generate your own "
                "'revision', 'recap', or 'revise previous chapter' tasks; focus "
                "entirely on new learning/practice from the pending chapters and "
                "backlog below.\n"
            )

        if recovery_week_active:
            prompt += (
                "\nRECOVERY WEEK ACTIVE: This student opted into a lighter, "
                "supportive recovery week. Do NOT introduce any brand-new "
                "chapter or topic they haven't started before -- only REVISE "
                "or PRACTICE tasks on material with at least some prior "
                "progress. Avoid HARD-difficulty content, and do not generate "
                "anything resembling a full mock/practice exam. Keep the tone "
                "of 'mood_note' calm, supportive, and low-pressure.\n"
            )

        if completed_tasks and completed_tasks.get('tasks'):
            completed_tasks_list = completed_tasks.get('tasks', [])
            completed_count = completed_tasks.get('count', 0)
            completed_total_hours = completed_tasks.get('total_hours', 0)

            prompt += f"\nCompleted today ({completed_count} tasks, {completed_total_hours:.1f}h) -- do NOT regenerate these:\n"
            for task in completed_tasks_list[:5]:
                prompt += f"- {task.get('title')} ({task.get('subject')}) - {task.get('hours')}h\n"
            if completed_count > 5:
                prompt += f"... +{completed_count - 5} more.\n"
        else:
            prompt += "\nNo tasks completed yet today.\n"

        
        if chapter_progress:
            prompt += "\nPending chapters (ALL subjects shown -- treat every one of them as part of today's planning universe):\n"
            for subject in chapter_progress:
                prompt += f"\n[{subject['subject']}]\n"
                for chapter in subject['chapters']:
                    status = chapter['status']
                    order_tag = f"#{chapter['order']} " if chapter.get('order') is not None else ""
                    prompt += f"- {order_tag}{chapter['name']} ({status})"
                    if chapter.get('difficulty'):
                        prompt += f" [{chapter['difficulty']}]"
                    if chapter.get('weightage_percent') is not None:
                        prompt += f" [weightage {chapter['weightage_percent']}%]"
                    if chapter.get('pending_sub_topics'):
                        subs = chapter['pending_sub_topics']
                        prompt += ": " + ", ".join(subs[:4])
                        if len(subs) > 4:
                            prompt += f" (+{len(subs) - 4} more)"
                    prompt += "\n"
        else:
            prompt += "\nNo pending chapters. All chapters completed!\n"

        
        if backlog_items:
            prompt += "\nBacklog (fell behind on these -- real debt, not optional):\n"
            for item in backlog_items[:5]:
                prompt += f"- {item['subject']} - {item['chapter']} (Priority: {item['priority']})\n"
            if len(backlog_items) > 5:
                prompt += f"... +{len(backlog_items) - 5} more.\n"
        else:
            prompt += "\nNo open backlog items.\n"

        
        if yesterday_summary and yesterday_summary.get('tasks'):
            not_done = [t for t in yesterday_summary['tasks'] if not t.get('completed')]
            done = [t for t in yesterday_summary['tasks'] if t.get('completed')]
            prompt += f"\nYesterday's plan ({yesterday_summary.get('total_hours', 0)}h planned):\n"
            if not_done:
                prompt += "NOT done (must carry over into today unless a higher-priority backlog item conflicts):\n"
                for t in not_done[:6]:
                    prompt += f"- {t.get('title')} ({t.get('subject')} - {t.get('chapter')}) - {t.get('hours')}h\n"
            if done:
                prompt += f"Done ({len(done)} tasks) -- for context only, do not repeat.\n"
        else:
            prompt += "\nNo plan was recorded for yesterday.\n"

        
        if regeneration_reason and (regeneration_reason.get('type') or regeneration_reason.get('note')):
            reason_type = regeneration_reason.get('type', 'GENERAL')
            guidance = self.REGEN_REASON_GUIDANCE.get(reason_type)
            prompt += "\nREGENERATION REQUEST: The student rejected the previous plan for today and asked for a new one."
            if guidance:
                prompt += " " + guidance
            note = (regeneration_reason.get('note') or '').strip()
            if note:
                prompt += f' Student\'s own note: "{note}"'
            prompt += " This takes priority over defaulting to a similar plan as before.\n"

        
        mood_display_map = {
            'ENERGETIC': 'Energetic',
            'FOCUSED': 'Focused',
            'NEUTRAL': 'Neutral',
            'TIRED': 'Tired',
            'STRESSED': 'Stressed',
        }
        mood_display = mood_display_map.get(mood, mood)

        prompt += f"""
Mood: {mood_display} | Energy: {plan.energy_level}/5 | Remaining hours to plan: {adjusted_hours:.1f}h (>=1.5h must be practice, not reading/watching).

Go chapter-wise, as deep as {days_left} days allow. For "Not Started"/"Partial" chapters start from fundamentals -- assume no prior knowledge not shown above. For "Partial" chapters, resume exactly after the last covered sub-topic; never repeat or skip.

## STRICT RULES (override soft preferences below)
1. CONTINUITY: A "Partial" chapter's next task resumes right after its last covered sub-topic. Never restart from the intro, never re-list a covered sub-topic.
2. SEQUENCING: Within a subject, don't start a new "Not Started" chapter with LEARN while an earlier-numbered chapter is still "Not Started"/"Partial", unless that earlier chapter is deprioritized as backlog.
3. CARRY-OVER: Every task listed above as "NOT done" from yesterday must reappear today (same chapter/sub-topic) unless a higher-priority backlog item conflicts -- explain the trade-off in "mood_note".
4. DEPTH: Every LEARN/REVISE task lists >=3 concrete sub_topics from the lists above, using exact names.
5. BACKLOG PRIORITY: If backlog exists, include >=1 task on the highest-priority item unless hours don't allow -- explain trade-off in "mood_note".
6. SUBJECT ROTATION & DIVERSITY (mandatory, this is the core of the goal): The plan must cover at least 2 different subjects today (from: {", ".join(all_subjects) if all_subjects else "the subjects above"}). Never let one subject dominate for consecutive days -- if a subject was covered yesterday, actively bring in one that wasn't (see "Subjects covered yesterday" above). Regardless of chapter status, include one Mathematics PRACTICE task every day{" (" + maths_subject_name + " -- problem-solving/PYQs, even if all its chapters are otherwise complete)" if has_maths else " (add a '" + maths_subject_name + "' practice task even though it's not in the pending list above)"}.
7. GOAL PACING: If the syllabus pace above shows the student is behind schedule, favor higher-weightage / higher-difficulty chapters and the subject(s) with the most pending sub-topics in the snapshot above; briefly note this trade-off in "mood_note". If on track, keep a balanced spread across subjects.
8. TIME REALISM: EASY 0.3-0.5h | MEDIUM 0.7-1.0h | HARD 1.2-1.8h | PRACTICE 1.0-1.5h | REVISE 0.5-0.8h | REVIEW 0.3-0.5h.
9. Total task hours must sum to ~{adjusted_hours:.1f} (+/- 0.2).
10. Must generate a 10 minute task for calculus and trignometery formula revison everyday irrespective of mood.

## GUIDANCE
- Tasks 30-90 min each; 10-min break after every 2 tasks.
- Energy {plan.energy_level}/5 -> {'high' if plan.energy_level >= 4 else 'moderate' if plan.energy_level >= 3 else 'low'} pace.
- Prefer finishing an in-progress chapter over starting a new one, all else equal, but never at the cost of ignoring a stalled subject from the snapshot above.
- Only use sub-topics listed above; do not invent new ones.

## RESPONSE FORMAT (JSON ONLY -- no markdown, no prose before/after)
"""
        response_format = """{
    "plan_name": "Study Plan - """ + date.today().strftime('%b %d, %Y') + """",
    "mood_note": "Brief note on how the plan adapts to today's mood/energy, any backlog/carry-over trade-offs, and how it keeps the student on pace for the full syllabus",
    "tasks": [
        {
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
        }
    ],
    "total_hours": """ + str(adjusted_hours) + """,
    "breakdown": {
        "subject_breakdown": {
            "Mathematics": 2.0,
            "Physics": 2.0,
            "Chemistry": 1.0
        },
        "study_tips": ["Tip 1", "Tip 2", "Tip 3"],
        "break_schedule": "Recommended break timing"
    }
}"""

        prompt += response_format

        return prompt

    def _parse_response(self, response_text):
        """
        Parse the AI response JSON.
        """
        if not response_text:
            return None

        try:
            clean_text = response_text.strip()
            if clean_text.startswith('```json'):
                clean_text = clean_text[7:]
            if clean_text.startswith('```'):
                clean_text = clean_text[3:]
            if clean_text.endswith('```'):
                clean_text = clean_text[:-3]
            clean_text = clean_text.strip()

            parsed = json.loads(clean_text)

            if 'tasks' not in parsed or not isinstance(parsed['tasks'], list):
                raise ValueError("Invalid response: missing tasks list")

            return parsed

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse AI response: {e}")
            logger.error(f"Response text: {response_text[:500]}...")
            return None
        except Exception as e:
            logger.error(f"Error parsing AI response: {e}")
            return None

    def _enforce_subject_diversity(self, parsed_response, subject_snapshot, yesterday_subjects,
                                    adjusted_hours, has_scheduled_revisions=False):
        if not parsed_response or not isinstance(parsed_response.get('tasks'), list):
            return parsed_response

        tasks = parsed_response['tasks']
        subjects_in_plan = {t.get('subject', '').strip() for t in tasks if t.get('subject')}
        all_subjects = [s['subject'] for s in subject_snapshot]
        has_maths_task = any('math' in (t.get('subject', '') or '').lower() for t in tasks)

        remaining_budget = float(adjusted_hours or 0) - sum(float(t.get('hours', 0)) for t in tasks)

        
        if not has_maths_task:
            maths_subject_name = next(
                (s for s in all_subjects if 'math' in s.lower()), "Mathematics"
            )
            maths_hours = min(1.0, max(0.5, remaining_budget)) if remaining_budget > 0 else 0.5
            tasks.append({
                "title": f"PRACTICE: {maths_subject_name} - Mixed Problem Solving",
                "description": "Daily Mathematics practice: solve a mixed set of problems / PYQs to keep problem-solving speed sharp.",
                "subject": maths_subject_name,
                "chapter": "Mixed Practice",
                "sub_topics": ["Problem solving", "Previous year questions"],
                "hours": round(maths_hours, 1),
                "difficulty": "MEDIUM",
                "priority": "HIGH",
                "type": "PRACTICE",
                "is_carry_over": False,
                "is_backlog": False,
            })
            subjects_in_plan.add(maths_subject_name)
            
        if len(subjects_in_plan) < 2 and len(all_subjects) > 1 and not has_scheduled_revisions:
            preferred = self._weakest_subject(
                subject_snapshot, exclude=subjects_in_plan | yesterday_subjects
            )
            other_subject = preferred or self._weakest_subject(subject_snapshot, exclude=subjects_in_plan)

            if other_subject:
                extra_hours = min(1.0, max(0.5, remaining_budget)) if remaining_budget > 0 else 0.5
                tasks.append({
                    "title": f"REVISE: {other_subject} - Quick Recap",
                    "description": f"Revise recently covered {other_subject} topics to keep the subject active and on pace.",
                    "subject": other_subject,
                    "chapter": "Revision",
                    "sub_topics": ["Recap of recent topics"],
                    "hours": round(extra_hours, 1),
                    "difficulty": "EASY",
                    "priority": "MEDIUM",
                    "type": "REVISE",
                    "is_carry_over": False,
                    "is_backlog": False,
                })

        parsed_response['tasks'] = tasks
        parsed_response['total_hours'] = round(sum(float(t.get('hours', 0)) for t in tasks), 1)
        return parsed_response

    def _mock_response(self, plan, user_profile, chapter_progress, completed_tasks,
                        completed_hours, subject_snapshot, yesterday_subjects,
                        regeneration_reason=None):
        """
        Generate a mock response when Gemini API is not available.
        Spans at least 2 subjects, always includes a Mathematics practice
        task, and prefers the subject most behind (and not covered
        yesterday) for its secondary focus -- instead of hardcoding Physics.
        """
        remaining_hours = float(plan.total_study_hours or 4.0) - float(completed_hours or 0)
        remaining_hours = max(1.0, remaining_hours)

        reason_type = (regeneration_reason or {}).get('type')
        if reason_type == 'TOO_HEAVY':
            remaining_hours = max(1.0, remaining_hours * 0.8)
        elif reason_type == 'TOO_LIGHT':
            remaining_hours = remaining_hours * 1.15

        all_subjects = [s['subject'] for s in subject_snapshot]
        maths_subject = next((s for s in all_subjects if 'math' in s.lower()), "Mathematics")

        exclude_for_secondary = {maths_subject} | yesterday_subjects
        if reason_type == 'WRONG_SUBJECTS':
            exclude_for_secondary = {maths_subject}
        secondary_subject = self._weakest_subject(
            subject_snapshot, exclude=exclude_for_secondary
        )
        if not secondary_subject:
            secondary_subject = self._weakest_subject(subject_snapshot, exclude={maths_subject})
        if not secondary_subject:
            secondary_subject = "Physics"

        
        chapter_name = "Foundational Concepts"
        sub_topic_names = ["Core concept review", "Fundamentals recap"]
        for subj in (chapter_progress or []):
            if subj['subject'] == secondary_subject and subj['chapters']:
                first_chapter = subj['chapters'][0]
                chapter_name = first_chapter['name']
                pending = first_chapter.get('pending_sub_topics') or sub_topic_names
                sub_topic_names = pending[:3] if len(pending) >= 3 else (pending + sub_topic_names)[:3]
                break

        tasks = [
            {
                "title": f"LEARN: {secondary_subject} - {chapter_name}",
                "description": f"Study the next unfinished portion of {chapter_name}, building on what's already been covered.",
                "subject": secondary_subject,
                "chapter": chapter_name,
                "sub_topics": sub_topic_names,
                "hours": min(1.5, remaining_hours * 0.3),
                "difficulty": "MEDIUM",
                "priority": "HIGH",
                "type": "LEARN",
                "is_carry_over": False,
                "is_backlog": False
            },
            {
                "title": f"PRACTICE: {secondary_subject} - {chapter_name} Problems",
                "description": f"Solve practice problems reinforcing {chapter_name}.",
                "subject": secondary_subject,
                "chapter": chapter_name,
                "sub_topics": sub_topic_names[:2],
                "hours": min(1.5, remaining_hours * 0.3),
                "difficulty": "MEDIUM",
                "priority": "MEDIUM",
                "type": "PRACTICE",
                "is_carry_over": False,
                "is_backlog": False
            },
            {
                "title": f"PRACTICE: {maths_subject} - Mixed Problem Solving",
                "description": "Daily Mathematics practice: solve a mixed set of problems / PYQs to keep problem-solving speed sharp.",
                "subject": maths_subject,
                "chapter": "Mixed Practice",
                "sub_topics": ["Problem solving", "Previous year questions"],
                "hours": min(1.5, remaining_hours * 0.4),
                "difficulty": "MEDIUM",
                "priority": "HIGH",
                "type": "PRACTICE",
                "is_carry_over": False,
                "is_backlog": False
            }
        ]

        total_task_hours = sum(t['hours'] for t in tasks)
        if total_task_hours > 0:
            scale_factor = remaining_hours / total_task_hours
            for task in tasks:
                task['hours'] = round(task['hours'] * scale_factor, 1)

        total_adjusted = sum(t['hours'] for t in tasks)
        if total_adjusted > remaining_hours:
            tasks[-1]['hours'] = round(tasks[-1]['hours'] - (total_adjusted - remaining_hours), 1)
            if tasks[-1]['hours'] < 0.3:
                tasks[-1]['hours'] = 0.3

        subject_breakdown = {}
        for t in tasks:
            subject_breakdown[t['subject']] = round(
                subject_breakdown.get(t['subject'], 0) + t['hours'], 1
            )

        reason_note_map = {
            'TOO_HEAVY': " Regenerated lighter, per your feedback that the last plan felt too heavy.",
            'TOO_LIGHT': " Regenerated with more depth, per your feedback that the last plan felt too light.",
            'WRONG_SUBJECTS': " Regenerated with a different subject mix, per your feedback.",
            'FRESH_TAKE': " Regenerated with a fresh take on today's tasks.",
        }
        mood_note = "This is a mock plan generated because the Gemini API is not available. The plan covers multiple subjects, including a Mathematics practice task, and favors the subject that's most behind."
        mood_note += reason_note_map.get(reason_type, "")

        return {
            "plan_name": f"Study Plan - {date.today().strftime('%b %d, %Y')}",
            "mood_note": mood_note,
            "tasks": tasks,
            "total_hours": round(sum(t['hours'] for t in tasks), 1),
            "breakdown": {
                "subject_breakdown": subject_breakdown,
                "study_tips": [
                    "Draw diagrams to visualize concepts",
                    "Practice with previous year questions",
                    "Review formulas daily"
                ],
                "break_schedule": "Take a 10-minute break after every 2 tasks"
            }
        }

    def _build_quiz_prompt(self, chapter_name, subject_name, exam_type, subtopic_names):
        subtopics_text = ", ".join(subtopic_names) if subtopic_names else chapter_name
        return f"""You are setting a short recall-check quiz for a student revising for {exam_type}.

Chapter: {chapter_name} ({subject_name})
Sub-topics to draw questions from: {subtopics_text}

Write exactly 5 multiple-choice questions that test genuine {exam_type}-level understanding of this chapter (not trivia) -- the kind of question that could appear in an actual {exam_type} paper. Vary difficulty across the 5 (roughly 2 easy/conceptual, 2 medium, 1 harder/application-based). Each question must have exactly 4 options, only one correct.

## RESPONSE FORMAT (JSON ONLY -- no markdown, no prose before/after)
{{
    "questions": [
        {{
            "question": "The question text",
            "option_a": "Option A text",
            "option_b": "Option B text",
            "option_c": "Option C text",
            "option_d": "Option D text",
            "correct_option": "A",
            "explanation": "One or two sentence explanation of why this is correct"
        }}
    ]
}}"""

    def _parse_quiz_response(self, response_text):
        """
        Parses/validates the quiz JSON. Returns None on any structural
        failure so the caller falls back to _mock_quiz_response - never
        returns a partial/malformed quiz to the frontend.
        """
        if not response_text:
            return None
        try:
            clean_text = response_text.strip()
            if clean_text.startswith('```json'):
                clean_text = clean_text[7:]
            if clean_text.startswith('```'):
                clean_text = clean_text[3:]
            if clean_text.endswith('```'):
                clean_text = clean_text[:-3]
            clean_text = clean_text.strip()

            parsed = json.loads(clean_text)
            questions = parsed.get('questions')
            if not isinstance(questions, list) or len(questions) == 0:
                raise ValueError("Invalid quiz response: missing questions list")

            required_keys = ('question', 'option_a', 'option_b', 'option_c', 'option_d', 'correct_option')
            valid_questions = [
                q for q in questions
                if all(k in q for k in required_keys) and q['correct_option'] in ('A', 'B', 'C', 'D')
            ]

            if len(valid_questions) < 5:
                logger.error(f"Quiz response only had {len(valid_questions)} valid questions, need 5")
                return None

            return valid_questions[:5]

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse quiz response: {e}")
            logger.error(f"Response text: {response_text[:500]}...")
            return None
        except Exception as e:
            logger.error(f"Error parsing quiz response: {e}")
            return None

    def _mock_quiz_response(self, chapter_name, subtopic_names):
        """Mock 5-question quiz used when Gemini is unavailable or parsing fails."""
        topics = subtopic_names or [chapter_name]
        mock_questions = []
        for i in range(5):
            topic = topics[i % len(topics)]
            mock_questions.append({
                "question": f"[Mock] Which statement best describes a core concept of '{topic}' in {chapter_name}?",
                "option_a": f"A correct, textbook-accurate statement about {topic}",
                "option_b": f"A plausible but incorrect statement about {topic}",
                "option_c": "An unrelated statement about a different topic entirely",
                "option_d": f"An overly broad, imprecise statement about {topic}",
                "correct_option": "A",
                "explanation": "This is a mock question generated because the AI quiz service was unavailable.",
            })
        return mock_questions