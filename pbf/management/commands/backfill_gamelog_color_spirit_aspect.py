from datetime import datetime

from django.core.management.base import BaseCommand
from frozendict import frozendict

from pbf.models import GameLog, Spirit

# current pbf/models.py
colors_to_emoji_map = frozendict({
        'blue': '💙',
        'green': '💚',
        'orange': '🧡',
        'purple': '💜',
        'red': '❤️',
        'yellow': '💛',
        'cyan': '🩵',
        'brown': '🤎',
        'pink': '🩷',
        'white': '🤍',
})

# git show cae27f77e29e94d31863a3f9cf0f760995b58852:pbf/models.py
colors_to_emoji_map_old = frozendict({
        'blue': '🔵',
        'green': '🟢',
        'orange': '🟠',
        'purple': '🟣',
        'red': '🔴',
        'yellow': '🟡',
})

emoji_to_color = frozendict({v: k for k, v in colors_to_emoji_map_old.items()} | {v: k for k, v in colors_to_emoji_map.items()})

class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument('--save', action='store_true', help='save')

    def handle(self, *args, **options):
        tstart = datetime.now()
        print(f"backfill start at {tstart}")

        by_name = {s.name: s for s in Spirit.objects.all()}
        # Shifting Memory of Ages was renamed
        by_name = frozendict({'Shifting': by_name['Memory']} | by_name)
        # Decided not to bother with the Exploratory Bringer spirit; more trouble than it's worth

        changes = []
        unknown_colour = set()
        unknown_spirit = set()
        too_many_players = set()
        no_player = set()

        for log in GameLog.objects.prefetch_related('game__gameplayer_set').all():
            words = log.text.split(maxsplit=2)
            heart = words[0] == '❤️' or len(words[0]) == 1 and words[0] != 'A'
            if heart:
                if color := emoji_to_color.get(words[0]):
                    spirit = by_name.get(words[1])

                    # try to match player by colour, then by spirit
                    players = log.game.gameplayer_set.filter(color=color).all()
                    if len(players) != 1:
                        players = log.game.gameplayer_set.filter(spirit=spirit).all()

                    aspect = ''
                    if len(players) == 1:
                        aspect = players[0].aspect or ''
                    elif players:
                        too_many_players.add((log.game.id, words[1], color))
                    else:
                        no_player.add((log.game.id, words[1], color))

                    if spirit:
                        changes.append((log.id, color, spirit, aspect, words[2]))
                    else:
                        changes.append((log.id, color, None, aspect, f'{words[1]} {words[2]}'))
                        unknown_spirit.add(words[1])
                else:
                    unknown_colour.add(words[0])

        if options['save']:
            # sqlite limit: 32766 variables.
            # experimented with some values; 4000 was still too many, while 2500 worked.
            # values between 2500 and 4000 could work but haven't been tested.
            GameLog.objects.bulk_update([GameLog(id=id, color=color, spirit=spirit, aspect=aspect, text=text) for id, color, spirit, aspect, text in changes], ['color', 'spirit', 'aspect', 'text'], batch_size=2500)

        print(f"{len(changes)} changes")
        print(f"unknown colours {unknown_colour}")
        print(f"unknown spirit {unknown_spirit}")
        print(f"too many players {too_many_players}")
        print(f"no player {no_player}")
        print(f"backfill end at {datetime.now()} took {datetime.now() - tstart}")
