import json
import logging
import re
from datetime import date
from django.conf import settings
from django.db import models
from google import genai
from users.models import Subject, Chapter, UserChapterProgress

logger = logging.getLogger(__name__)


class GeminiPlanGenerator:
    """
    AI-powered study plan generator using Google Gemini/Gemma API
    """
    
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.mock_mode = getattr(settings, 'AI_MOCK_MODE', False)
        self.model_name = getattr(settings, 'GEMINI_MODEL_NAME', 'gemma-4-31b-it')
        
        print("=============")
        print(f"API Key: {self.api_key[:20]}..." if self.api_key else "No API Key")
        print(f"Mock Mode: {self.mock_mode}")
        print(f"Model: {self.model_name}")
        print("=============")
        
        if not self.mock_mode and self.api_key:
            try:
                self.client = genai.Client(api_key=self.api_key)
                logger.info(f"Gemini API client initialized successfully")
                self.model_available = True
                print("✅ Gemini client initialized successfully!")
            except Exception as e:
                logger.error(f"Failed to initialize Gemini client: {e}")
                print(f"❌ Failed to initialize Gemini client: {e}")
                self.client = None
                self.model_available = False
                self.mock_mode = True
        else:
            self.client = None
            self.model_available = False
            if self.mock_mode:
                logger.info("Gemini API in mock mode")
            else:
                logger.warning("No Gemini API key found. Using mock mode.")
    
    def generate_plan(self, user_profile, plan, progress_data, pending_tasks=None, backlogs=None, history=None):
        """
        Generate a study plan using Gemini/Gemma API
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
        if self.mock_mode or not self.model_available:
            print("🔧 Using mock response (API not available)")
            ai_response = self._mock_response(plan, progress_data, user_profile)
            parsed_response = ai_response
        else:
            print("🤖 Calling Gemma API...")
            ai_response_text = self._call_gemma(prompt)
            print(f"📝 Raw AI Response Length: {len(ai_response_text)} characters")
            parsed_response = self._parse_response(ai_response_text)
        
        # Print the parsed response for debugging
        print("\n" + "="*80)
        print("📋 PARSED RESPONSE:")
        print("="*80)
        print(json.dumps(parsed_response, indent=2))
        print("="*80 + "\n")
        
        return parsed_response
    
    def _call_gemma(self, prompt):
        """
        Call the Gemma model using the new Google GenAI SDK
        """
        try:
            # ✅ EXACT same call as test code
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
            )
            
            return response.text
            
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            print(f"❌ Gemini API error: {e}")
            # Return mock response as dict (not text)
            return self._mock_response(None, None, None)

    def _build_prompt(self, user_profile, plan, progress_data, pending_tasks=None, backlogs=None, history=None):
        """
        Build the AI prompt with all user data - OPTIMIZED to avoid token limits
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
        # BUILD THE PROMPT - SHORTER VERSION
        # ============================================================
        
        # Section 1: Student Profile
        coaching_text = "Self-Study" if not coaching_data['has_coaching'] else f"Coaching: {coaching_data['coaching_display']}"
        
        # Build subject progress summary (shorter)
        subject_summary = []
        for subject in subject_progress:
            status_icon = "✅" if subject['percentage'] >= 100 else "🔴" if subject['percentage'] < 40 else "📝"
            subject_summary.append(f"{subject['icon']} {subject['name']}: {subject['percentage']}% ({subject['completed']}/{subject['total']}) {status_icon}")
        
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
{chr(10).join(subject_summary)}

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
Start with foundational topics in each subject.
"""
        elif pending_chapters:
            prompt += f"""
## PENDING CHAPTERS
"""
            for ch in pending_chapters[:8]:
                prompt += f"- {ch.get('subject', 'Unknown')}: {ch.get('name', 'Unnamed')}\n"
            if len(pending_chapters) > 8:
                prompt += f"... and {len(pending_chapters) - 8} more\n"
        else:
            prompt += """
## PENDING CHAPTERS
✅ All chapters completed! Time for revision.
"""
        
        # Section 3: Backlogs (only if present)
        if backlogs and len(backlogs) > 0:
            prompt += f"""
## BACKLOGS (DO NOT include these topics)
"""
            for b in backlogs[:3]:
                if hasattr(b, 'title'):
                    prompt += f"- {b.title}\n"
            if len(backlogs) > 3:
                prompt += f"... and {len(backlogs) - 3} more\n"
        
        # Section 4: Pending Tasks (only if present)
        if pending_tasks and len(pending_tasks) > 0:
            prompt += f"""
## PENDING TASKS (MUST include today)
"""
            for idx, task in enumerate(pending_tasks[:3], 1):
                prompt += f"{idx}. {task.title} ({task.subject}, {float(task.estimated_hours)}h)\n"
            if len(pending_tasks) > 3:
                prompt += f"... and {len(pending_tasks) - 3} more\n"
        
        # Section 5: Coaching Instructions
        if coaching_data['has_coaching']:
            prompt += """
## COACHING INSTRUCTIONS
- Use coaching modules, class notes, and DPPs
- Include coaching material practice
"""
        else:
            prompt += """
## SELF-STUDY INSTRUCTIONS
- Use NCERT textbooks and reference books
- Practice from NCERT exercises
"""

        # Section 6: Instructions (shorter)
        mood_instruction = {
            'FOCUSED': 'Challenge with difficult topics',
            'MOTIVATED': 'Include ambitious goals',
            'NEUTRAL': 'Balanced moderate plan',
            'BURNT_OUT': 'Light topics, more breaks',
            'ANXIOUS': 'Easy topics, build confidence'
        }.get(mood, 'Balanced approach')

        prompt += f"""
## INSTRUCTIONS
1. Total: {total_hours} hours today
2. Practice: {total_hours * 0.3:.1f} hours
3. Mood: {mood_instruction}
4. Tasks: 30-90 minutes each
5. Breaks: 10 min after every 2 tasks
6. {'Prioritize pending tasks' if pending_tasks else 'Focus on weak subjects'}
7. {'Avoid backlog topics' if backlogs else ''}
8. Energy: {energy_level}/5 - {'Challenging' if energy_level >= 4 else 'Moderate' if energy_level >= 3 else 'Light'}

## RESPONSE FORMAT (JSON ONLY)
Return ONLY valid JSON with this exact structure. No markdown, no explanation.

{{
    "plan_name": "Study Plan - [Date]",
    "mood_note": "Brief note about mood adaptation",
    "tasks": [
        {{
            "title": "Task title",
            "description": "What to study and materials to use",
            "subject": "Subject name",
            "chapter": "Chapter/topic name",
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
        "break_schedule": "Break timing"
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

    def _parse_response(self, response_text):
        """
        Parse Gemini response and extract JSON.
        Handles malformed JSON and markdown.
        """
        # If response is already a dict, return it directly
        if isinstance(response_text, dict):
            return response_text
        
        # If response is None or empty
        if not response_text:
            print("⚠️ Empty response received, using mock response")
            return self._mock_response(None, None, None)
        
        try:
            # Clean the response
            text = str(response_text).strip()
            
            # Remove markdown code blocks if present
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()
            
            # Try to find JSON if there's extra text
            if not text.startswith('{'):
                json_match = re.search(r'\{[\s\S]*\}', text)
                if json_match:
                    text = json_match.group()
            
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
            logger.error(f"Response preview: {response_text[:500]}")
            print(f"⚠️ JSON parse error, using mock response: {e}")
            return self._mock_response(None, None, None)
        except Exception as e:
            logger.error(f"Parse error: {e}")
            print(f"⚠️ Parse error, using mock response: {e}")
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
        
        # Use weak subjects from progress_data if available
        weak_subjects = progress_data.get('weak_subjects', []) if progress_data else []
        
        for i in range(num_tasks):
            # Prioritize weak subjects
            if weak_subjects and i < len(weak_subjects):
                subject = weak_subjects[i % len(weak_subjects)]
            else:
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
            subject = weak_subjects[0] if weak_subjects else subjects[0]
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