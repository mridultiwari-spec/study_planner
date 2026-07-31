# users/management/commands/backfill_streaks.py
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from users.models import UserProfile, DailyHistory
from users.streak_utils import get_effective_today


class Command(BaseCommand):
    help = 'Backfill streaks for existing users based on DailyHistory'

    def handle(self, *args, **options):
        today = get_effective_today()
        profiles = UserProfile.objects.all()
        
        self.stdout.write(f'Starting streak backfill for {profiles.count()} users...')
        
        for profile in profiles:
            self.stdout.write(f'Processing {profile.full_name}...')
            
            # Get all study days from DailyHistory
            study_days = DailyHistory.objects.filter(
                user=profile,
                completed_tasks__gt=0
            ).values_list('entry_date', flat=True).order_by('entry_date')
            
            if not study_days:
                self.stdout.write(f'  No study history found for {profile.full_name}')
                profile.current_streak = 0
                profile.longest_streak = 0
                profile.last_study_date = None
                profile.save()
                continue
            
            # Calculate streak with 2-day grace period
            current_streak = 0
            longest_streak = 0
            last_date = None
            
            for study_date in study_days:
                if last_date is None:
                    current_streak = 1
                elif (study_date - last_date).days <= 2:  # 2-day gap allowed
                    current_streak += 1
                else:
                    current_streak = 1
                
                longest_streak = max(longest_streak, current_streak)
                last_date = study_date
            
            # If last study was more than 2 days ago, current streak is 0
            if last_date and (today - last_date).days > 2:
                current_streak = 0
            
            # Update profile
            profile.current_streak = current_streak
            profile.longest_streak = longest_streak
            profile.last_study_date = last_date
            profile.streak_updated_at = timezone.now()
            profile.save()
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'  {profile.full_name}: {profile.current_streak} day streak, '
                    f'longest: {profile.longest_streak}'
                )
            )
        
        self.stdout.write(self.style.SUCCESS('Streak backfill completed!'))