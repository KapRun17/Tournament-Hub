# tournaments/models.py
from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError

# Типы турниров
TOURNAMENT_TYPES = [
    ('league', 'Лига'),
    ('playoff', 'Плей-офф'),
    ('mixed', 'Смешанный'),
]

# Позиции игроков
PLAYER_POSITIONS = [
    ('GK', 'Вратарь'),
    ('DEF', 'Защитник'),
    ('MID', 'Полузащитник'),
    ('FWD', 'Нападающий'),
]

# Типы событий
EVENT_TYPES = [
    ('goal', 'Гол'),
    ('yellow_card', 'Жёлтая карточка'),
    ('red_card', 'Красная карточка'),
]

# Типы раундов плей-офф
PLAYOFF_ROUNDS = [
    ('final', 'Финал'),
    ('semi', 'Полуфинал'),
    ('quarter', 'Четвертьфинал'),
    ('round_of_16', '1/16'),
    ('round_of_32', '1/32'),
]

class Tournament(models.Model):
    name = models.CharField('Название', max_length=200, unique=True)
    tournament_type = models.CharField(
        'Тип турнира',
        max_length=20,
        choices=TOURNAMENT_TYPES,
        default='league'
    )
    start_date = models.DateField('Дата начала')
    end_date = models.DateField('Дата окончания')
    created_at = models.DateTimeField('Создан', auto_now_add=True)

    class Meta:
        verbose_name = 'Турнир'
        verbose_name_plural = 'Турниры'
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def get_standings(self):
        """
        Возвращает турнирную таблицу для лигового турнира.
        """
        from .models import Team  # либо уже импортировано выше
        teams = self.teams.all()
        standings = []

        for team in teams:
            home_matches = team.home_matches.filter(is_played=True)
            away_matches = team.away_matches.filter(is_played=True)

            total_matches = home_matches.count() + away_matches.count()
            wins = draws = losses = goals_for = goals_against = 0

            for match in home_matches:
                goals_for += match.home_score
                goals_against += match.away_score
                if match.home_score > match.away_score:
                    wins += 1
                elif match.home_score == match.away_score:
                    draws += 1
                else:
                    losses += 1

            for match in away_matches:
                goals_for += match.away_score
                goals_against += match.home_score
                if match.away_score > match.home_score:
                    wins += 1
                elif match.away_score == match.home_score:
                    draws += 1
                else:
                    losses += 1

            points = wins * 3 + draws
            goal_diff = goals_for - goals_against

            standings.append({
                'team': team,
                'matches': total_matches,
                'wins': wins,
                'draws': draws,
                'losses': losses,
                'goals_for': goals_for,
                'goals_against': goals_against,
                'goal_diff': goal_diff,
                'points': points,
            })

        # Сортировка: очки → разница → забито → имя
        standings.sort(key=lambda x: (-x['points'], -x['goal_diff'], -x['goals_for'], x['team'].name))
        return standings
    
    #Генерация сетки плей-офф
    def generate_playoff_bracket(self, teams):
        """
        Генерирует сетку плей-офф из списка команд (должно быть 2, 4, 8, 16...).
        Удаляет старые матчи и создаёт новые.
        """
        from math import log2

        n = len(teams)
        if n < 2 or (n & (n - 1)) != 0:
            raise ValueError("Количество команд должно быть степенью двойки (2, 4, 8, 16...)")

        # Удаляем старые матчи
        self.playoff_matches.all().delete()

        rounds = []
        current_teams = list(teams)
        round_names = ['final', 'semi', 'quarter', 'round_of_16', 'round_of_32']

        round_index = 0
        while len(current_teams) > 1:
            next_round = []
            round_name = round_names[round_index] if round_index < len(round_names) else f'round_{len(current_teams)}'

            # Создаём пары
            for i in range(0, len(current_teams), 2):
                team1 = current_teams[i]
                team2 = current_teams[i + 1]
                PlayoffMatch.objects.create(
                    tournament=self,
                    round=round_name,
                    team1=team1,
                    team2=team2
                )
                # Заглушка победителя — пока просто первая команда (для демо)
                next_round.append(team1)

            current_teams = next_round
            round_index += 1


class Team(models.Model):
    """
    Модель футбольной команды.
    """
    name = models.CharField('Название команды', max_length=100, unique=True)
    emblem = models.ImageField(
        'Эмблема',
        upload_to='team_emblems/',
        blank=True,
        null=True
    )
    home_color = models.CharField('Цвет домашней формы', max_length=7, default='#0000FF')  # HEX
    away_color = models.CharField('Цвет гостевой формы', max_length=7, default='#FFFFFF')
    tournament = models.ForeignKey(
        Tournament,
        on_delete=models.CASCADE,
        related_name='teams',
        verbose_name='Турнир'
    )

    class Meta:
        verbose_name = 'Команда'
        verbose_name_plural = 'Команды'
        unique_together = ('name', 'tournament')  # Одно имя — одна команда в турнире

    def __str__(self):
        return f"{self.name} ({self.tournament.name})"


class Player(models.Model):
    """
    Модель игрока.
    """
    first_name = models.CharField('Имя', max_length=50)
    last_name = models.CharField('Фамилия', max_length=50)
    number = models.PositiveSmallIntegerField(
        'Номер',
        validators=[MinValueValidator(1)]
    )
    position = models.CharField(
        'Позиция',
        max_length=10,
        choices=PLAYER_POSITIONS,
        default='MID'
    )
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name='players',
        verbose_name='Команда'
    )

    class Meta:
        verbose_name = 'Игрок'
        verbose_name_plural = 'Игроки'
        unique_together = ('number', 'team')  # Номер уникален в команде

    def __str__(self):
        return f"{self.last_name} {self.first_name} (#{self.number}, {self.team.name})"


class Match(models.Model):
    """
    Модель матча.
    """
    tournament = models.ForeignKey(
        Tournament,
        on_delete=models.CASCADE,
        related_name='matches',
        verbose_name='Турнир'
    )
    home_team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name='home_matches',
        verbose_name='Хозяева'
    )
    away_team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name='away_matches',
        verbose_name='Гости'
    )
    date = models.DateTimeField('Дата и время матча')
    home_score = models.PositiveIntegerField('Голы хозяев', default=0)
    away_score = models.PositiveIntegerField('Голы гостей', default=0)
    is_played = models.BooleanField('Матч сыгран', default=False)

    class Meta:
        verbose_name = 'Матч'
        verbose_name_plural = 'Матчи'
        # Запрещаем одинаковые пары команд в одном турнире на одно время
        unique_together = ('tournament', 'home_team', 'away_team', 'date')

    def __str__(self):
        return f"{self.home_team.name} vs {self.away_team.name} ({self.date.strftime('%d.%m.%Y')})"
    
    def clean(self):
        super().clean()
        if self.home_team == self.away_team:
            raise ValidationError({
                'away_team': 'Команда не может играть сама с собой.'
            })

    def save(self, *args, **kwargs):
        self.full_clean()  # Запускаем валидацию при сохранении
        super().save(*args, **kwargs)


class MatchEvent(models.Model):
    """
    Событие в матче: гол, карточка и т.д.
    """
    match = models.ForeignKey(
        Match,
        on_delete=models.CASCADE,
        related_name='events',
        verbose_name='Матч'
    )
    player = models.ForeignKey(
        Player,
        on_delete=models.CASCADE,
        related_name='events',
        verbose_name='Игрок'
    )
    event_type = models.CharField(
        'Тип события',
        max_length=20,
        choices=EVENT_TYPES
    )
    minute = models.PositiveSmallIntegerField('Минута', null=True, blank=True)
    assist_by = models.ForeignKey(
        Player,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assists',
        verbose_name='Ассистент'
    )

    class Meta:
        verbose_name = 'Событие в матче'
        verbose_name_plural = 'События в матче'
        ordering = ['minute']

    def clean(self):
        """
        Валидация события:
        - Игрок не может быть одновременно автором гола и ассистентом.
        - Ассистент может быть None (пустым).
        """
        super().clean()

        if self.event_type == 'goal':
            if self.assist_by and self.player == self.assist_by:
                raise ValidationError({
                    'assist_by': 'Игрок не может отдать пас самому себе.'
                })

    def save(self, *args, **kwargs):
        # Обязательно вызываем clean() при сохранении
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.player} – {self.get_event_type_display()} ({self.minute}’)"


class PlayoffMatch(models.Model):
    """
    Матч в системе плей-офф (один матч на вылет).
    """
    tournament = models.ForeignKey(
        Tournament,
        on_delete=models.CASCADE,
        related_name='playoff_matches',
        verbose_name='Турнир'
    )
    round = models.CharField(
        'Раунд',
        max_length=20,
        choices=PLAYOFF_ROUNDS
    )
    team1 = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name='+',
        verbose_name='Команда 1'
    )
    team2 = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name='+',
        verbose_name='Команда 2'
    )
    match_date = models.DateTimeField('Дата матча', blank=True, null=True)
    winner = models.ForeignKey(
        Team,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='+',
        verbose_name='Победитель'
    )
    is_played = models.BooleanField('Сыгран', default=False)

    class Meta:
        verbose_name = 'Плей-офф матч'
        verbose_name_plural = 'Плей-офф матчи'
        unique_together = ('tournament', 'round', 'team1', 'team2')

    def __str__(self):
        return f"{self.team1.name} vs {self.team2.name} ({self.get_round_display()})"
    
    def clean(self):
        super().clean()
        if self.team1 == self.team2:
            raise ValidationError({
                'team2': 'Команда не может играть сама с собой.'
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)