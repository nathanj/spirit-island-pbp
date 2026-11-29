import datetime
import ipaddress
import os
from collections.abc import Iterable
from uuid import UUID

from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404
from ninja import Field, ModelSchema, NinjaAPI

from .models import (
    Card,
    Game,
    GameLog,
    GamePlayer,
    GamePlayerImpendingWithEnergy,
    Presence,
    Spirit,
)

api = NinjaAPI()

class SpiritSchema(ModelSchema):
    class Meta:
        model = Spirit
        fields = ('id', 'name')

class CardSchema(ModelSchema):
    class Meta:
        model = Card
        fields = ('id', 'name')

class ImpendingSchema(ModelSchema):
    card: CardSchema
    class Meta:
        model = GamePlayerImpendingWithEnergy
        fields = ('energy', 'in_play', 'this_turn')

class PresenceSchema(ModelSchema):
    class Meta:
        model = Presence
        fields = ('opacity', 'energy', 'elements')

class GamePlayerSchema(ModelSchema):
    spirit: SpiritSchema
    hand: list[CardSchema] = [] #noqa: RUF012
    discard: list[CardSchema] = [] #noqa: RUF012
    play: list[CardSchema] = [] #noqa: RUF012
    selection: list[CardSchema] = [] #noqa: RUF012
    days: list[CardSchema] = [] #noqa: RUF012
    scenario: list[CardSchema] = [] #noqa: RUF012
    healing: list[CardSchema] = [] #noqa: RUF012
    impending: list[ImpendingSchema] = Field([], alias="gameplayerimpendingwithenergy_set")
    presence: list[PresenceSchema] = Field([], alias="presence_set")
    class Meta:
        model = GamePlayer
        fields = (
                'name', 'color', 'aspect',
                'ready', 'paid_this_turn', 'gained_this_turn',
                'energy', 'last_unready_energy', 'last_ready_energy',
                'bargain_paid_this_turn', 'bargain_cost_per_turn',
                'temporary_sun', 'temporary_moon', 'temporary_fire', 'temporary_air', 'temporary_water', 'temporary_earth', 'temporary_plant', 'temporary_animal',
                'permanent_sun', 'permanent_moon', 'permanent_fire', 'permanent_air', 'permanent_water', 'permanent_earth', 'permanent_plant', 'permanent_animal',
                'spirit_specific_resource', 'spirit_specific_per_turn_flags',
                )

class GameSchema(ModelSchema):
    class Meta:
        model = Game
        fields = ('id', 'name', 'discord_channel', 'scenario')

class GameDetailSchema(ModelSchema):
    players: list[GamePlayerSchema] = Field([], alias="gameplayer_set")
    minor_deck: list[CardSchema] = [] #noqa: RUF012
    major_deck: list[CardSchema] = [] #noqa: RUF012
    discard_pile: list[CardSchema] = [] #noqa: RUF012
    class Meta:
        model = Game
        # we've not exported the screenshots, because it's not obvious how we would do it.
        fields = ('id', 'name', 'discord_channel', 'scenario', 'always_suffix_screenshot')

class GameLogSchema(ModelSchema):
    class Meta:
        model = GameLog
        fields = ('id', 'date')
    # declared here instead of fields so that long values don't fail validation:
    # taking them from fields means the model's max lengths are used,
    # however sqlite database does not constrain stored values to the max length,
    # so discarding a large number of minors will result in text longer than the max length.
    text: str
    spoiler_text: str
    images: str | None

class InvalidIP(Exception):
    pass

def get_ip(request: HttpRequest) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    if 'HTTP_X_FORWARDED_FOR' in request.META:
        return ipaddress.ip_address(request.META["HTTP_X_FORWARDED_FOR"])
    else:
        return ipaddress.ip_address(request.META["REMOTE_ADDR"])

@api.exception_handler(InvalidIP)
def on_invalid_ip(request: HttpRequest, exc: InvalidIP) -> HttpResponse:
    ip = get_ip(request)
    return api.create_response(request, {"detail": f"Unauthenticated source IP: {ip}"}, status=401)

def ip_whitelist(request: HttpRequest) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    ALLOWED_IPS = (os.getenv('ALLOWED_IPS') or '127.0.0.1,::1').split(',')
    ip_networks = [ipaddress.ip_network(allowed_ip.strip()) for allowed_ip in ALLOWED_IPS]
    ip = get_ip(request)
    for network in ip_networks:
        if ip in network:
            return ip
    raise InvalidIP

@api.get("/ip", auth=ip_whitelist)
def ip(request: HttpRequest) -> str:
    return f"Authenticated client, IP = {request.auth}" # type: ignore[attr-defined]

@api.post("/game/{game_id}/link/{channel_id}", auth=ip_whitelist)
def game_link(request: HttpRequest, game_id: UUID, channel_id: int) -> str:
    game = get_object_or_404(Game, pk=game_id)
    Game.objects.filter(discord_channel=channel_id).update(discord_channel='')
    game.discord_channel = channel_id
    game.save()
    return "ok"

@api.get("/game", response=list[GameSchema])
def game_list(request: HttpRequest) -> Iterable[Game]:
    return Game.objects.all()

@api.get("/game/{game_id}", response=GameDetailSchema)
def game(request: HttpRequest, game_id: UUID) -> Game:
    return get_object_or_404(Game, pk=game_id)

@api.get("/game/{game_id}/log", response=list[GameLogSchema])
def gamelogs(request: HttpRequest, game_id: UUID, after: int | None = None) -> Iterable[GameLog]:
    game = get_object_or_404(Game, pk=game_id)
    if after is None:
        return game.gamelog_set.all()
    else:
        return game.gamelog_set.filter(pk__gt=after)

@api.get("/logage", response=int)
def logage(request: HttpRequest) -> int:
    # We could filter by games with a channel_id,
    # so that logs for games that aren't going to be relayed don't affect the log age.
    # But it would be a more complex query for little gain,
    # because including non-relayed games would only ever make us too cautious to restart.
    # It would never make us restart unsafely.

    # TODO: Could a gamelog with lower ID ever have a later creation date?
    # if so, query by max date (probably need to add an index on that column) instead of id.
    log = GameLog.objects.last()
    if not log:
        return 0
    return (datetime.datetime.now(datetime.UTC) - log.date).seconds
