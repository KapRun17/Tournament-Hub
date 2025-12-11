# tournaments/tests.py
from django.test import TestCase
from django.core.exceptions import ValidationError
from .models import Tournament, Team, Player, Match, MatchEvent

class TournamentModelTest(TestCase):
    """Тесты для модели Tournament и расчёта турнирной таблицы."""

    def setUp(self):
        """Создаём турнир, команды и игроков для всех тестов."""
        self.tournament = Tournament.objects.create(
            name="Тестовый турнир",
            tournament_type='league',
            start_date='2025-01-01',
            end_date='2025-12-31'
        )
        self.team_a = Team.objects.create(
            name="Команда А",
            tournament=self.tournament
        )
        self.team_b = Team.objects.create(
            name="Команда Б",
            tournament=self.tournament
        )
        self.player1 = Player.objects.create(
            first_name="Иван",
            last_name="Иванов",
            number=10,
            position="FWD",
            team=self.team_a
        )
        self.player2 = Player.objects.create(
            first_name="Петр",
            last_name="Петров",
            number=9,
            position="FWD",
            team=self.team_b
        )

    def test_match_cannot_be_self_play(self):
        """Команда не может играть сама с собой."""
        match = Match(
            tournament=self.tournament,
            home_team=self.team_a,
            away_team=self.team_a,  # одна и та же команда
            date='2025-06-01 18:00',
            home_score=0,
            away_score=0
        )
        with self.assertRaises(ValidationError):
            match.full_clean()  # вызывает clean()

    def test_match_event_cannot_assist_to_self(self):
        """Игрок не может отдать пас самому себе."""
        match = Match.objects.create(
            tournament=self.tournament,
            home_team=self.team_a,
            away_team=self.team_b,
            date='2025-06-01 18:00',
            home_score=1,
            away_score=0,
            is_played=True
        )
        event = MatchEvent(
            match=match,
            player=self.player1,
            event_type='goal',
            assist_by=self.player1  # сам себе
        )
        with self.assertRaises(ValidationError):
            event.full_clean()

    def test_standings_calculation(self):
        """Проверка корректного расчёта турнирной таблицы."""
        # Матч: Команда А 2:1 Команда Б
        Match.objects.create(
            tournament=self.tournament,
            home_team=self.team_a,
            away_team=self.team_b,
            date='2025-06-01 18:00',
            home_score=2,
            away_score=1,
            is_played=True
        )
        # Матч: Команда Б 0:0 Команда А
        Match.objects.create(
            tournament=self.tournament,
            home_team=self.team_b,
            away_team=self.team_a,
            date='2025-06-08 18:00',
            home_score=0,
            away_score=0,
            is_played=True
        )

        standings = self.tournament.get_standings()
        self.assertEqual(len(standings), 2)

        # Команда А: 1 победа, 1 ничья → 4 очка, +1 разница
        team_a_stats = next(item for item in standings if item['team'] == self.team_a)
        self.assertEqual(team_a_stats['points'], 4)
        self.assertEqual(team_a_stats['goal_diff'], 1)

        # Команда Б: 1 поражение, 1 ничья → 1 очко, -1 разница
        team_b_stats = next(item for item in standings if item['team'] == self.team_b)
        self.assertEqual(team_b_stats['points'], 1)
        self.assertEqual(team_b_stats['goal_diff'], -1)

        # Команда А выше в таблице
        self.assertEqual(standings[0]['team'], self.team_a)