# tournaments/admin.py
from django.contrib import admin
from django.forms import ModelForm
from django.core.exceptions import ValidationError
from .models import Tournament, Team, Player, Match, MatchEvent, PlayoffMatch


class MatchForm(ModelForm):
    class Meta:
        model = Match
        fields = '__all__'

    def clean(self):
        cleaned_data = super().clean()
        home_team = cleaned_data.get('home_team')
        away_team = cleaned_data.get('away_team')
        tournament = cleaned_data.get('tournament')

        # Проверка: команды из одного турнира
        if home_team and away_team and tournament:
            if home_team.tournament != tournament or away_team.tournament != tournament:
                raise ValidationError("Обе команды должны участвовать в выбранном турнире.")

        # Автоматическая отметка "сыгран", если есть голы
        home_score = cleaned_data.get('home_score', 0)
        away_score = cleaned_data.get('away_score', 0)
        if (home_score or away_score) and (home_score is not None and away_score is not None):
            cleaned_data['is_played'] = True

        return cleaned_data


class MatchEventInline(admin.TabularInline):
    model = MatchEvent
    extra = 3  # Сколько пустых форм показывать


@admin.register(Tournament)
class TournamentAdmin(admin.ModelAdmin):
    list_display = ('name', 'tournament_type', 'start_date', 'end_date')
    list_filter = ('tournament_type', 'start_date')
    search_fields = ('name',)


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ('name', 'tournament', 'home_color', 'away_color')
    list_filter = ('tournament',)
    search_fields = ('name',)


@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    list_display = ('last_name', 'first_name', 'number', 'position', 'team')
    list_filter = ('position', 'team__tournament')
    search_fields = ('last_name', 'first_name', 'team__name')


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    form = MatchForm
    inlines = [MatchEventInline]  # ← события прямо в форме матча
    list_display = ('home_team', 'away_team', 'date', 'home_score', 'away_score', 'is_played')
    list_filter = ('tournament', 'is_played', 'date')
    search_fields = ('home_team__name', 'away_team__name')
    list_editable = ('home_score', 'away_score', 'is_played')


@admin.register(PlayoffMatch)
class PlayoffMatchAdmin(admin.ModelAdmin):
    list_display = ('tournament', 'round', 'team1', 'team2', 'winner', 'is_played')
    list_filter = ('tournament', 'round', 'is_played')
    list_editable = ('winner', 'is_played')