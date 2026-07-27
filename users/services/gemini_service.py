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

    def _build_prompt(self, user_profile, plan, chapter_progress, backlog_items, yesterday_summary, mood, adjusted_hours, completed_tasks, completed_hours):
        """
        Build the prompt for Gemini API
        """
        # Get user info
        exam_type = user_profile.get_target_examination_display() if user_profile.target_examination else "JEE"
        coaching_name = user_profile.get_coaching_name_display() if user_profile.has_coaching else "No coaching"
        batch = user_profile.get_coaching_batch_display() if user_profile.coaching_batch else "N/A"
        
        # Calculate days left if exam date exists
        days_left = 0
        if user_profile.expected_exam_date:
            days_left = (user_profile.expected_exam_date - date.today()).days
            if days_left < 0:
                days_left = 0
        prompt = f"""I am {user_profile.user.get_full_name() or user_profile.user.email}, a {user_profile.get_academic_status_display()} student preparing for {exam_type}. I am a student at {coaching_name}, attending {batch} batch. I have decided to study {user_profile.study_hours} hours every day, and my exam has {days_left} days left.

I have already completed {completed_hours:.1f} hours of study today. I need to generate tasks for the remaining {adjusted_hours:.1f} hours.

"""
        if completed_tasks and completed_tasks.get('tasks'):
            completed_tasks_list = completed_tasks.get('tasks', [])
            completed_count = completed_tasks.get('count', 0)
            completed_total_hours = completed_tasks.get('total_hours', 0)
            
            prompt += f"""
I have already completed {completed_count} tasks today, which account for {completed_total_hours:.1f} hours of study.
These completed tasks should NOT be regenerated. Here are the completed tasks for reference:
"""
            for task in completed_tasks_list[:5]:
                prompt += f"""
- {task.get('title')} ({task.get('subject')}) - {task.get('hours')}h
"""
            if completed_count > 5:
                prompt += f"... and {completed_count - 5} more completed tasks.\n"
        else:
            prompt += "You have not completed any tasks yet today.\n"
        
        if chapter_progress:
            prompt += f"""
Here are my pending chapters (only chapters with incomplete sub-topics are shown):
"""
            for subject in chapter_progress:
                prompt += f"\n{subject['subject']}:\n"
                for chapter in subject['chapters'][:10]:
                    status = chapter['status']
                    prompt += f"  {chapter['name']} -- {status}\n"
                    if chapter.get('pending_sub_topics'):
                        prompt += "      Sub-topics: "
                        prompt += ", ".join(chapter['pending_sub_topics'][:5])
                        if len(chapter['pending_sub_topics']) > 5:
                            prompt += f" ... and {len(chapter['pending_sub_topics']) - 5} more"
                        prompt += "\n"
        else:
            prompt += "\nYou have no pending chapters. All chapters are completed! 🎉\n"
        
        if backlog_items:
            prompt += f"""
Here are my current backlog items (topics I fell behind on and still owe myself):
"""
            for item in backlog_items[:5]:
                prompt += f"""
- {item['subject']} - {item['chapter']} (Priority: {item['priority']})"""
            if len(backlog_items) > 5:
                prompt += f"\n... and {len(backlog_items) - 5} more backlog items."
        else:
            prompt += "\nNo open backlog items.\n"
        
        if yesterday_summary:
            prompt += f"""
No plan was recorded for yesterday.
"""
        else:
            prompt += "\nNo plan was recorded for yesterday.\n"
        
        mood_display_map = {
            'HAPPY': 'Happy',
            'FOCUSED': 'Focused',
            'NEUTRAL': 'Neutral',
            'TIRED': 'Tired',
            'STRESSED': 'Stressed',
        }
        mood_display = mood_display_map.get(mood, mood)
        
        prompt += f"""
Today I am feeling {mood_display}, with an energy level of {plan.energy_level}/5. Based on this, my remaining study hours for today are {adjusted_hours:.1f} hours (of which about 1.5 hours should be practice, not just reading or watching).

I want to go chapter-wise and study as deeply as the {days_left} days remaining allow. For every "Not Started" or "Partial" chapter, start from the fundamentals -- do not assume prior knowledge I haven't demonstrated. For "Partial" chapters, continue exactly from where I left off using the sub-topics already covered above; do not repeat them and do not skip ahead past what's unfinished.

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
7. Total hours across all tasks must sum to approximately {adjusted_hours:.1f} (+/- 0.2).

## GUIDANCE
- Tasks should be 30-90 minutes each; insert a 10-minute break after every 2 tasks.
- Energy level {plan.energy_level}/5 -> {'high' if plan.energy_level >= 4 else 'moderate' if plan.energy_level >= 3 else 'low'} pace.
- Prefer finishing an in-progress chapter over starting a new one, all else equal.
- For each task, use the sub-topics from the list provided above. Do not invent new sub-topics.

## RESPONSE FORMAT (JSON ONLY -- no markdown, no prose before/after)
"""
        response_format = """{
    "plan_name": "Study Plan - """ + date.today().strftime('%b %d, %Y') + """",
    "mood_note": "Brief note on how the plan adapts to today's mood/energy, and any backlog/carry-over trade-offs made",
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

    def _mock_response(self, plan, user_profile, completed_tasks, completed_hours):
        """
        Generate a mock response when Gemini API is not available.
        """
        remaining_hours = float(plan.total_study_hours or 4.0) - float(completed_hours or 0)
        remaining_hours = max(1.0, remaining_hours)
        
        tasks = [
            {
                "title": "LEARN: Physics - Kinematics (Basics)",
                "description": "Study the fundamental concepts of motion, including frame of reference, distance vs displacement, and speed vs velocity.",
                "subject": "Physics",
                "chapter": "Kinematics",
                "sub_topics": [
                    "Frame of Reference and Motion",
                    "Distance vs Displacement",
                    "Speed vs Velocity"
                ],
                "hours": min(1.5, remaining_hours * 0.3),
                "difficulty": "MEDIUM",
                "priority": "HIGH",
                "type": "LEARN",
                "is_carry_over": False,
                "is_backlog": False
            },
            {
                "title": "LEARN: Physics - Kinematics (1D Motion)",
                "description": "Deep dive into motion in one dimension, position-time graphs, and kinematic equations.",
                "subject": "Physics",
                "chapter": "Kinematics",
                "sub_topics": [
                    "Motion in One Dimension",
                    "Position-Time Graph and Velocity",
                    "Uniformly Accelerated Motion and Kinematic Equations"
                ],
                "hours": min(2.0, remaining_hours * 0.4),
                "difficulty": "HARD",
                "priority": "HIGH",
                "type": "LEARN",
                "is_carry_over": False,
                "is_backlog": False
            },
            {
                "title": "PRACTICE: Physics - Kinematics Problems",
                "description": "Solve practice problems on motion, graphs, and kinematic equations.",
                "subject": "Physics",
                "chapter": "Kinematics",
                "sub_topics": [
                    "Position-Time Graph and Velocity",
                    "Uniformly Accelerated Motion and Kinematic Equations"
                ],
                "hours": min(1.5, remaining_hours * 0.3),
                "difficulty": "MEDIUM",
                "priority": "MEDIUM",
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
        
        return {
            "plan_name": f"Study Plan - {date.today().strftime('%b %d, %Y')}",
            "mood_note": "This is a mock plan generated because the Gemini API is not available. The plan focuses on foundational concepts.",
            "tasks": tasks,
            "total_hours": round(sum(t['hours'] for t in tasks), 1),
            "breakdown": {
                "subject_breakdown": {"Physics": round(sum(t['hours'] for t in tasks if t['subject'] == 'Physics'), 1)},
                "study_tips": [
                    "Draw diagrams to visualize concepts",
                    "Practice with previous year questions",
                    "Review formulas daily"
                ],
                "break_schedule": "Take a 10-minute break after every 2 tasks"
            }
        }