# users/services/gemini_service.py

import json
import logging
from datetime import date
from django.conf import settings
from django.db import models
import google.generativeai as genai

from users.models import Subject, Chapter, UserChapterProgress

logger = logging.getLogger(__name__)


class GeminiPlanGenerator:
    """
    AI-powered study plan generator using Google Gemini API
    """
    
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.mock_mode = getattr(settings, 'AI_MOCK_MODE', False)
        print("=============")
        print(self.api_key)
        print("=============")
        
        if not self.mock_mode and self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel('gemini-1.5-flash')
                logger.info("Gemini API initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Gemini: {e}")
                self.model = None
                self.mock_mode = True
        else:
            self.model = None
            if self.mock_mode:
                logger.info("Gemini API in mock mode")
            else:
                logger.warning("No Gemini API key found. Using mock mode.")
    
    def generate_plan(self, user_profile, plan, progress_data, pending_tasks=None, backlogs=None, history=None):
        """
        Generate a study plan using Gemini API
        """
        # 1. Build the prompt
        prompt = self._build_prompt(user_profile, plan, progress_data, pending_tasks, backlogs, history)
        
        # Print the prompt for debugging
        print("\n" + "="*80)
        print("📝 PROMPT SENT TO GEMINI:")
        print("="*80)
        print(prompt)
        print("="*80 + "\n")
        
        # 2. Get AI response
        if self.mock_mode or not self.model:
            ai_response = self._mock_response(plan, progress_data, user_profile)
            # Mock response returns dict, so we don't need to parse it
            parsed_response = ai_response
        else:
            ai_response_text = self._call_gemini(prompt)
            # Parse the text response
            parsed_response = self._parse_response(ai_response_text)
        
        # Print the parsed response for debugging
        print("\n" + "="*80)
        print("📋 PARSED RESPONSE:")
        print("="*80)
        print(json.dumps(parsed_response, indent=2))
        print("="*80 + "\n")
        
        return parsed_response
    
    def _build_prompt(self, user_profile, plan, progress_data, pending_tasks=None, backlogs=None, history=None):
        """
        Build the AI prompt with all user data
        """
        # Get user details
        user_name = user_profile.full_name or "Student"
        target_exam = user_profile.get_target_examination_display()
        academic_status = user_profile.get_academic_status_display()
        study_hours_base = float(user_profile.study_hours or 4.0)
        
        # Get coaching data
        coaching_data = self._get_coaching_data(user_profile)
        
        # Get exam date
        today = date.today()
        exam_date = user_profile.expected_exam_date
        days_remaining = (exam_date - today).days if exam_date else 0
        
        # Mood data
        mood = plan.mood_at_creation or "NEUTRAL"
        energy_level = plan.energy_level or 3
        total_hours = float(plan.total_study_hours or study_hours_base)
        
        # Progress data
        total_chapters = progress_data.get('total_chapters', 0)
        completed_chapters = progress_data.get('completed_chapters', 0)
        weak_subjects = progress_data.get('weak_subjects', [])
        strong_subjects = progress_data.get('strong_subjects', [])
        pending_chapters = progress_data.get('pending_chapters', [])
        
        # Determine plan type
        plan_type = "continuation" if pending_tasks and len(pending_tasks) > 0 else "fresh"
        plan_description = {
            "continuation": "Continue from previous day's pending tasks",
            "fresh": "Start fresh with new topics"
        }.get(plan_type, "fresh")
        
        # Check if all chapters are pending
        total_pending = len(pending_chapters)
        all_pending = (total_pending == total_chapters and total_chapters > 0)
        
        # Get subject progress for display
        subject_progress = self._get_subject_progress(user_profile)
        
        # ============================================================
        # BUILD THE PROMPT
        # ============================================================
        
        # Section 1: Student Profile
        coaching_text = "Self-Study (No Coaching)" if not coaching_data['has_coaching'] else f"Coaching: {coaching_data['coaching_display']} ({coaching_data['coaching_batch'] or 'Batch Not Specified'})"
        
        prompt = f"""You are an expert academic tutor and study planner for JEE/NEET aspirants. Create a personalized daily study plan.

## STUDENT PROFILE
- Name: {user_name}
- Target Exam: {target_exam}
- Academic Status: {academic_status}
- Days Remaining: {max(0, days_remaining)} days
- {coaching_text}
- Base Study Hours: {study_hours_base} hours/day
- Adjusted Study Hours: {total_hours} hours (adjusted based on mood)

## MOOD & ENERGY
- Mood Today: {mood}
- Energy Level: {energy_level}/5
- Plan Type: {plan_type} - {plan_description}

## CURRENT PROGRESS
- Total Chapters: {total_chapters}
- Completed Chapters: {completed_chapters}
- Completion Rate: {round(completed_chapters/total_chapters*100, 1) if total_chapters > 0 else 0}%

### Subject-wise Progress:
"""
        
        for subject in subject_progress:
            bar = self._create_progress_bar(subject['percentage'])
            status = "✅" if subject['percentage'] >= 100 else "🔴" if subject['percentage'] < 40 else "📝"
            prompt += f"- {subject['icon']} {subject['name']}: {subject['percentage']}% {bar} ({subject['completed']}/{subject['total']}) {status}\n"
        
        prompt += f"""
### Weak Subjects (Need more focus):
{', '.join(weak_subjects[:3]) if weak_subjects else 'None specified'}

### Strong Subjects (Can review quickly):
{', '.join(strong_subjects[:3]) if strong_subjects else 'None specified'}
"""
        
        # Section 2: Pending Chapters
        if all_pending:
            prompt += f"""
## PENDING CHAPTERS
⚠️ ALL {total_chapters} chapters across all subjects are pending.

📌 RECOMMENDED STRATEGY:
- Start with foundational topics in each subject
- Build basics before moving to advanced topics
- One chapter per subject per day (max 3 chapters total)
- Focus on understanding concepts, not speed
"""
        elif pending_chapters:
            prompt += f"""
## PENDING CHAPTERS
"""
            for ch in pending_chapters[:10]:
                prompt += f"- {ch.get('subject', 'Unknown')}: {ch.get('name', 'Unnamed')}\n"
            if len(pending_chapters) > 10:
                prompt += f"... and {len(pending_chapters) - 10} more chapters\n"
        else:
            prompt += """
## PENDING CHAPTERS
✅ All chapters completed! Time for revision.
"""
        
        # Section 3: Backlogs
        if backlogs and len(backlogs) > 0:
            prompt += f"""
## BACKLOGS (DO NOT include these topics in today's plan)
Avoid these topics today as they are already in backlog:
"""
            for b in backlogs[:5]:
                if hasattr(b, 'title'):
                    prompt += f"- {b.title}\n"
                elif isinstance(b, dict):
                    prompt += f"- {b.get('title', 'Unknown')}\n"
            if len(backlogs) > 5:
                prompt += f"... and {len(backlogs) - 5} more\n"
        
        # Section 4: Pending Tasks
        if pending_tasks and len(pending_tasks) > 0:
            prompt += f"""
## PENDING TASKS (Carry Over from Previous Day)
You MUST include these tasks in today's plan:
"""
            for idx, task in enumerate(pending_tasks[:5], 1):
                prompt += f"{idx}. {task.title} ({task.subject}, {float(task.estimated_hours)}h)\n"
            if len(pending_tasks) > 5:
                prompt += f"... and {len(pending_tasks) - 5} more\n"
        
        # Section 5: History
        if history and len(history) > 0:
            prompt += f"""
## RECENT STUDY HISTORY (Last {min(len(history), 7)} days)
"""
            for h in history[:7]:
                if hasattr(h, 'date') and hasattr(h, 'completion_percentage'):
                    date_str = h.date.strftime('%b %d') if hasattr(h.date, 'strftime') else str(h.date)
                    prompt += f"- {date_str}: {h.completion_percentage}% completion\n"
                elif isinstance(h, dict):
                    date_str = h.get('date', 'Unknown')
                    prompt += f"- {date_str}: {h.get('completion_percentage', 0)}%\n"
        
        # Section 6: Coaching Instructions
        if coaching_data['has_coaching']:
            prompt += f"""
## COACHING-SPECIFIC INSTRUCTIONS
- Primary Study Material: Coaching modules, class notes, and DPPs
- Practice Source: Coaching DPPs and module problems
- Revision: Coaching notes and important questions
- Include 2-3 tasks from coaching material
- Allocate time for solving coaching's DPPs
- Review topics covered in coaching classes
- Note doubts for next coaching class
"""
        else:
            prompt += """
## SELF-STUDY INSTRUCTIONS
- Primary Study Material: NCERT textbooks
- Practice Source: NCERT back exercises, reference books
- Recommended Books:
  - Physics: HC Verma, DC Pandey
  - Chemistry: OP Tandon, NCERT
  - Mathematics: RD Sharma, Cengage
- Start with NCERT (read thoroughly)
- Complete NCERT back exercises
- Move to reference book problems
- Create self-notes for revision
- Practice previous year questions
"""

        # Section 7: Instructions
        mood_instructions = {
            'FOCUSED': 'Challenge with difficult topics and practice problems',
            'MOTIVATED': 'Include ambitious goals and extra practice',
            'NEUTRAL': 'Balanced plan with moderate difficulty',
            'BURNT_OUT': 'Light topics, more breaks, shorter sessions',
            'ANXIOUS': 'Easy topics, confidence-building tasks'
        }
        mood_instruction = mood_instructions.get(mood, 'Balanced approach')

        # Calculate practice hours
        practice_hours = total_hours * 0.3

        prompt += f"""
## INSTRUCTIONS
1. Total study time: {total_hours} hours for today
2. Practice time: {practice_hours:.1f} hours
3. Mood-based approach: {mood_instruction}
4. Tasks should be 30-90 minutes each
5. Include 10-minute breaks after every 2 tasks
6. {'Prioritize pending tasks first' if pending_tasks else 'Focus on weak subjects'}
7. {'Avoid backlog topics' if backlogs else ''}
8. Energy level {energy_level}/5 - {'Challenging' if energy_level >= 4 else 'Moderate' if energy_level >= 3 else 'Light'}
9. If all sub-topics completed → mark chapter as COMPLETED
10. Assign realistic time based on topic difficulty

## RESPONSE FORMAT (JSON ONLY)
Return ONLY valid JSON with this exact structure. No markdown, no explanation.

{{
    "plan_name": "Study Plan - [Date]",
    "mood_note": "Brief note about how the plan adapts to the mood",
    "tasks": [
        {{
            "title": "Task title (clear and specific)",
            "description": "Detailed description of what to study and materials to use",
            "subject": "Subject name",
            "chapter": "Specific chapter/topic name",
            "sub_topics": ["Subtopic 1", "Subtopic 2"],
            "hours": 1.0,
            "difficulty": "EASY|MEDIUM|HARD",
            "priority": "HIGH|MEDIUM|LOW",
            "type": "LEARN|PRACTICE|REVISE|REVIEW"
        }}
    ],
    "total_hours": {total_hours},
    "breakdown": {{
        "subject_breakdown": {{
            "Mathematics": 2.0,
            "Physics": 2.0,
            "Chemistry": 1.0
        }},
        "study_tips": ["Tip 1", "Tip 2", "Tip 3"],
        "break_schedule": "Recommended break timing"
    }}
}}

Generate a realistic, achievable, and personalized study plan for today.
"""
        return prompt

    def _get_coaching_data(self, user_profile):
        """Get coaching data from user profile"""
        coaching_display = {
            'physicswallah': 'PhysicsWallah',
            'resonance': 'Resonance',
            'allen': 'Allen',
            'akash': 'Akash',
            'unacademy': 'Unacademy',
        }
        
        return {
            'has_coaching': user_profile.has_coaching if user_profile else False,
            'coaching_name': user_profile.coaching_name if user_profile else None,
            'coaching_display': coaching_display.get(user_profile.coaching_name, 'Coaching') if user_profile and user_profile.has_coaching else None,
            'coaching_batch': user_profile.coaching_batch if user_profile else None,
        }

    def _get_subject_progress(self, user_profile):
        """Get subject-wise progress for the user"""
        user = user_profile.user
        
        # Determine exam prefix
        exam_prefix = 'JEE'
        if user_profile.target_examination:
            exam_prefix = user_profile.target_examination.split('_')[0].upper()
        
        # Get subjects
        subjects = Subject.objects.filter(
            models.Q(exam_type='BOTH') | models.Q(exam_type=exam_prefix)
        ).order_by('display_order')
        
        subject_data = []
        
        for subject in subjects:
            chapters = Chapter.objects.filter(subject=subject)
            total = chapters.count()
            
            if total == 0:
                continue
                
            completed = UserChapterProgress.objects.filter(
                user=user,
                chapter__in=chapters,
                status='Completed'
            ).count()
            
            percentage = round((completed / total * 100), 1)
            
            subject_data.append({
                'name': subject.name,
                'icon': subject.icon or '📚',
                'total': total,
                'completed': completed,
                'percentage': percentage,
            })
        
        return subject_data

    def _create_progress_bar(self, percentage):
        """Create visual progress bar"""
        filled = int(percentage / 10)
        empty = 10 - filled
        return "█" * filled + "░" * empty

    def _call_gemini(self, prompt):
        """Call Gemini API with the prompt"""
        try:
            generation_config = {
                "temperature": 0.7,
                "top_p": 0.95,
                "max_output_tokens": 2000,
            }
            
            response = self.model.generate_content(
                prompt,
                generation_config=generation_config
            )
            
            return response.text
            
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            # Return mock response as dict (not text)
            return self._mock_response(None, None, None)

    def _parse_response(self, response_text):
        """
        Parse Gemini response and extract JSON.
        Handles both string and dict responses.
        """
        # If response is already a dict, return it directly
        if isinstance(response_text, dict):
            return response_text
        
        # If response is None or empty
        if not response_text:
            return self._mock_response(None, None, None)
        
        try:
            # Clean the response
            text = str(response_text).strip()
            
            # Remove markdown code blocks if present
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()
            
            # Parse JSON
            data = json.loads(text)
            
            # Validate required fields
            if 'tasks' not in data:
                raise ValueError("Missing 'tasks' field in response")
            
            if not data.get('tasks'):
                raise ValueError("No tasks in response")
            
            return data
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}")
            logger.error(f"Response: {response_text}")
            return self._mock_response(None, None, None)
        except Exception as e:
            logger.error(f"Parse error: {e}")
            return self._mock_response(None, None, None)

    def _mock_response(self, plan, progress_data, user_profile):
        """Mock response for testing without API"""
        total_hours = float(plan.total_study_hours) if plan and plan.total_study_hours else 4.0
        mood = plan.mood_at_creation if plan else "NEUTRAL"
        
        # Determine task difficulty based on mood
        difficulty_map = {
            'FOCUSED': 'HARD',
            'MOTIVATED': 'HARD',
            'NEUTRAL': 'MEDIUM',
            'BURNT_OUT': 'EASY',
            'ANXIOUS': 'EASY'
        }
        difficulty = difficulty_map.get(mood, 'MEDIUM')
        
        # Determine subjects based on exam
        exam = "JEE"
        if user_profile and user_profile.target_examination:
            exam = user_profile.target_examination
        elif plan and plan.user:
            exam = plan.user.target_examination or 'jee_2027'
        
        if 'neet' in exam.lower():
            subjects = ['Biology', 'Chemistry', 'Physics']
        else:
            subjects = ['Mathematics', 'Physics', 'Chemistry']
        
        # Get coaching status
        has_coaching = user_profile.has_coaching if user_profile else False
        material_text = "coaching modules and DPPs" if has_coaching else "NCERT and reference books"
        
        # Generate tasks
        tasks = []
        hours_per_task = 1.0
        num_tasks = int(total_hours / hours_per_task)
        remaining = total_hours - (num_tasks * hours_per_task)
        
        for i in range(num_tasks):
            subject = subjects[i % len(subjects)]
            chapter_num = i + 1
            tasks.append({
                'title': f"Study {subject} - Chapter {chapter_num}",
                'description': f"Study {subject} from {material_text}. Complete practice problems.",
                'subject': subject,
                'chapter': f"Chapter {chapter_num}",
                'sub_topics': [f"Topic {chapter_num}.1", f"Topic {chapter_num}.2"],
                'hours': hours_per_task,
                'difficulty': difficulty,
                'priority': 'HIGH' if i < 2 else 'MEDIUM',
                'type': 'LEARN' if i % 2 == 0 else 'PRACTICE'
            })
        
        if remaining > 0:
            subject = subjects[0]
            tasks.append({
                'title': f"Extra {subject} Practice",
                'description': f"Additional practice from {material_text}",
                'subject': subject,
                'chapter': "Practice Session",
                'sub_topics': ["Mixed Problems"],
                'hours': round(remaining, 1),
                'difficulty': difficulty,
                'priority': 'MEDIUM',
                'type': 'PRACTICE'
            })
        
        # Subject breakdown
        subject_breakdown = {}
        for task in tasks:
            subject_breakdown[task['subject']] = subject_breakdown.get(task['subject'], 0) + task['hours']
        
        study_tips = [
            'Take a 10-minute break every hour',
            'Review difficult concepts twice',
            'Stay hydrated during study sessions'
        ]
        
        if has_coaching:
            study_tips.append('Review coaching notes before starting')
            study_tips.append('Complete DPPs on time')
        else:
            study_tips.append('Read NCERT thoroughly')
            study_tips.append('Start with easy problems, increase difficulty gradually')
        
        return {
            'plan_name': f"Study Plan - {date.today().strftime('%b %d, %Y')}",
            'mood_note': f"Plan adjusted for {mood} mood (Energy: {plan.energy_level if plan else 3}/5)",
            'tasks': tasks,
            'total_hours': total_hours,
            'breakdown': {
                'subject_breakdown': subject_breakdown,
                'study_tips': study_tips,
                'break_schedule': 'Study 60min → Break 10min → Study 60min → Break 10min → Study 30min'
            }
        }