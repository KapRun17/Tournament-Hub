# tournaments/views.py
from django.shortcuts import render
from .models import Tournament, Player
from django.db.models import Count, Q

def tournament_list(request):
    tournaments = Tournament.objects.all().order_by('-start_date')
    return render(request, 'tournaments/tournament_list.html', {
        'tournaments': tournaments
    })


# Детали турнира с таблицей
def tournament_detail(request, tournament_id):
    tournament = Tournament.objects.get(id=tournament_id)
    
    # Порядок раундов для корректного отображения
    playoff_round_order = [
        ('round_of_32', '1/32'),
        ('round_of_16', '1/16'),
        ('quarter', 'Четвертьфинал'),
        ('semi', 'Полуфинал'),
        ('final', 'Финал'),
    ]
    
    standings = []
    if tournament.tournament_type in ['league', 'mixed']:
        standings = tournament.get_standings()

    return render(request, 'tournaments/tournament_detail.html', {
        'tournament': tournament,
        'standings': standings,
        'playoff_round_order': playoff_round_order,
    })


def player_stats(request):
    """
    Статистика игроков: голы, ассисты, карточки.
    """
    players = Player.objects.prefetch_related('events', 'assists').all()
    stats = []

    for player in players:
        goals = player.events.filter(event_type='goal').count()
        assists = player.assists.filter(event_type='goal').count()  # ассисты — это голы, где он assist_by
        yellows = player.events.filter(event_type='yellow_card').count()
        reds = player.events.filter(event_type='red_card').count()

        stats.append({
            'player': player,
            'goals': goals,
            'assists': assists,
            'points': goals + assists,  # гол+пас
            'yellows': yellows,
            'reds': reds,
        })

    # Сортировка: сначала по гол+пас, потом по голам
    stats.sort(key=lambda x: (-x['points'], -x['goals'], x['player'].last_name))

    return render(request, 'tournaments/player_stats.html', {
        'stats': stats
    })


def playoff_bracket(request, tournament_id):
    tournament = Tournament.objects.get(id=tournament_id)
    matches = tournament.playoff_matches.all().order_by('round')

    # Группировка по раундам для отображения "дерева"
    from collections import defaultdict
    rounds = defaultdict(list)
    for match in matches:
        rounds[match.get_round_display()].append(match)

    # Сортируем раунды в порядке: 1/16 → 1/8 → ... → Финал
    round_order = {
        '1/32': 0, '1/16': 1, 'Четвертьфинал': 2,
        'Полуфинал': 3, 'Финал': 4
    }
    sorted_rounds = sorted(rounds.items(), key=lambda x: round_order.get(x[0], 999))

    return render(request, 'tournaments/playoff_bracket.html', {
        'tournament': tournament,
        'rounds': sorted_rounds,
    })