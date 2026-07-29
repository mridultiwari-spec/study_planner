from django.core.management.base import BaseCommand
from users.views import update_weekly_leaderboard, get_effective_today, get_week_start_for_leaderboard


class Command(BaseCommand):
    help = 'Update weekly leaderboard cache'

    def add_arguments(self, parser):
        parser.add_argument(
            '--week-start',
            type=str,
            help='Week start date in YYYY-MM-DD format',
        )

    def handle(self, *args, **options):
        week_start = options.get('week_start')
        
        if week_start:
            from datetime import datetime
            week_start = datetime.strptime(week_start, '%Y-%m-%d').date()
        else:
            effective_today = get_effective_today()
            week_start = get_week_start_for_leaderboard(effective_today)
        
        count = update_weekly_leaderboard(week_start)
        
        self.stdout.write(
            self.style.SUCCESS(f'✅ Leaderboard updated for week starting {week_start}')
        )
        self.stdout.write(
            self.style.SUCCESS(f'   {count} users ranked')
        )