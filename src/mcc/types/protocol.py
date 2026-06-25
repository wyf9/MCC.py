from __future__ import annotations

from dataclasses import dataclass
from enum import IntFlag, StrEnum
from typing import Literal, TypedDict

JsonPrimitive = str | int | float | bool | None
JsonValue = JsonPrimitive | list["JsonValue"] | dict[str, "JsonValue"]
JsonArray = list[JsonValue]
JsonObject = dict[str, JsonValue]


class Direction(StrEnum):
    SOUTH = "South"
    WEST = "West"
    NORTH = "North"
    EAST = "East"
    UP = "Up"
    DOWN = "Down"
    NORTHEAST = "NorthEast"
    SOUTHEAST = "SouthEast"
    SOUTHWEST = "SouthWest"
    NORTHWEST = "NorthWest"


class Hand(StrEnum):
    MAIN_HAND = "MainHand"
    OFF_HAND = "OffHand"


class InteractType(StrEnum):
    INTERACT = "Interact"
    ATTACK = "Attack"
    INTERACT_AT = "InteractAt"


class WindowActionType(StrEnum):
    LEFT_CLICK = "LeftClick"
    RIGHT_CLICK = "RightClick"
    MIDDLE_CLICK = "MiddleClick"
    SHIFT_CLICK = "ShiftClick"
    DROP_ITEM = "DropItem"
    DROP_ITEM_STACK = "DropItemStack"
    START_DRAG_LEFT = "StartDragLeft"
    START_DRAG_RIGHT = "StartDragRight"
    START_DRAG_MIDDLE = "StartDragMiddle"
    ADD_DRAG_LEFT = "AddDragLeft"
    ADD_DRAG_RIGHT = "AddDragRight"
    ADD_DRAG_MIDDLE = "AddDragMiddle"
    END_DRAG_LEFT = "EndDragLeft"
    END_DRAG_RIGHT = "EndDragRight"
    END_DRAG_MIDDLE = "EndDragMiddle"


class EntityActionType(StrEnum):
    START_SNEAKING = "StartSneaking"
    STOP_SNEAKING = "StopSneaking"
    LEAVE_BED = "LeaveBed"
    START_SPRINTING = "StartSprinting"
    STOP_SPRINTING = "StopSprinting"
    START_JUMP_WITH_HORSE = "StartJumpWithHorse"
    STOP_JUMP_WITH_HORSE = "StopJumpWithHorse"
    OPEN_HORSE_INVENTORY = "OpenHorseInventory"
    START_FLYING_WITH_ELYTRA = "StartFlyingWithElytra"


class CommandBlockMode(StrEnum):
    SEQUENCE = "Sequence"
    AUTO = "Auto"
    REDSTONE = "Redstone"


class CommandBlockFlags(IntFlag):
    TRACK_OUTPUT = 0x01
    IS_CONDITIONAL = 0x02
    AUTOMATIC = 0x04


class MapIconType(StrEnum):
    WHITE_ARROW = "White_Arrow"
    GREEN_ARROW = "Green_Arrow"
    RED_ARROW = "Red_Arrow"
    BLUE_ARROW = "Blue_Arrow"
    WHITE_CROSS = "White_Cross"
    RED_POINTER = "Red_Pointer"
    WHITE_CIRCLE = "White_Circle"
    SMALL_WHITE_CIRCLE = "Small_White_Circle"
    MANSION = "Mansion"
    TEMPLE = "Temple"
    WHITE_BANNER = "White_Banner"
    ORANGE_BANNER = "Orange_Banner"
    MAGENTA_BANNER = "Magenta_Banner"
    LIGHT_BLUE_BANNER = "Light_Blue_Banner"
    YELLOW_BANNER = "Yellow_Banner"
    LIME_BANNER = "Lime_Banner"
    PINK_BANNER = "Pink_Banner"
    GRAY_BANNER = "Gray_Banner"
    LIGHT_GRAY_BANNER = "Light_Gray_Banner"
    CYAN_BANNER = "Cyan_Banner"
    PURPLE_BANNER = "Purple_Banner"
    BLUE_BANNER = "Blue_Banner"
    BROWN_BANNER = "Brown_Banner"
    GREEN_BANNER = "Green_Banner"
    RED_BANNER = "Red_Banner"
    BLACK_BANNER = "Black_Banner"
    TREASURE_MARKER = "Treasure_Marker"


DIRECTION_NAMES = tuple(member.value for member in Direction)
HAND_NAMES = tuple(member.value for member in Hand)
INTERACT_TYPE_NAMES = tuple(member.value for member in InteractType)
WINDOW_ACTION_TYPE_NAMES = tuple(member.value for member in WindowActionType)
ENTITY_ACTION_TYPE_NAMES = tuple(member.value for member in EntityActionType)
COMMAND_BLOCK_MODE_NAMES = tuple(member.value for member in CommandBlockMode)
COMMAND_BLOCK_FLAG_NAMES = (
    "TrackOutput",
    "IsConditional",
    "Automatic",
)
MAP_ICON_TYPE_NAMES = tuple(member.value for member in MapIconType)

DirectionInput = Direction | str | int
HandInput = Hand | str | int
InteractTypeInput = InteractType | str | int
WindowActionTypeInput = WindowActionType | str | int
EntityActionTypeInput = EntityActionType | str | int
CommandBlockModeInput = CommandBlockMode | str | int
CommandBlockFlagsInput = CommandBlockFlags | int


class Location(TypedDict):
    x: float
    y: float
    z: float


class Item(TypedDict, total=False):
    type: str
    count: int
    durability: int
    nbt: JsonValue


class Entity(TypedDict, total=False):
    id: int
    uuid: str
    name: str
    customNameJson: str | None
    isCustomNameVisible: bool
    customName: str | None
    latency: int
    type: str
    location: Location
    yaw: float
    pitch: float
    objectData: int
    health: float
    item: Item | None
    pose: str
    metadata: JsonObject
    equipment: JsonValue


class MapIcon(TypedDict, total=False):
    type: MapIconType
    x: int
    z: int
    direction: int
    displayName: str


@dataclass(frozen=True, slots=True)
class CloseInfo:
    code: int
    reason: str
    was_clean: bool


MccSocketCloseInfo = CloseInfo


@dataclass(frozen=True, slots=True)
class RawProtocolEnvelope:
    event: str
    data: str


@dataclass(frozen=True, slots=True)
class RawProtocolEvent:
    envelope: RawProtocolEnvelope
    event: str
    raw_data: str
    data: JsonValue | None


@dataclass(frozen=True, slots=True)
class OnWsCommandResponsePayload:
    success: bool
    request_id: str
    message: str | None


@dataclass(frozen=True, slots=True)
class OnMccCommandResponsePayload:
    command: str
    status: str
    result: str


MccCommandResponsePayload = OnWsCommandResponsePayload


class OnChatPrivatePayload(TypedDict):
    sender: str
    message: str
    rawText: str


class OnChatPublicPayload(TypedDict):
    sender: str
    message: str
    rawText: str


class OnTeleportRequestPayload(TypedDict):
    sender: str
    rawText: str


class OnChatRawPayload(TypedDict):
    text: str
    json: str | None


class OnDisconnectPayload(TypedDict):
    reason: str
    message: str


class OnBlockBreakAnimationPayload(TypedDict):
    entity: Entity
    location: Location
    stage: int


class OnEntityAnimationPayload(TypedDict):
    entity: Entity
    animation: int


class OnServerTpsUpdatePayload(TypedDict):
    tps: float


class OnTimeUpdatePayload(TypedDict):
    worldAge: int
    timeOfDay: int


class OnInternalCommandResult(TypedDict):
    status: str
    result: str


class OnInternalCommandPayload(TypedDict):
    commandName: str
    commandParams: str
    result: OnInternalCommandResult


class OnHeldItemChangePayload(TypedDict):
    slot: int


class OnHealthUpdatePayload(TypedDict):
    health: float
    food: float


class OnExplosionPayload(TypedDict):
    location: Location
    strength: float
    recordcount: int


class OnSetExperiencePayload(TypedDict):
    experienceBar: float
    level: int
    totalExperience: int


class OnGamemodeUpdatePayload(TypedDict):
    playerName: str
    uuid: str
    gamemode: int


class OnLatencyUpdatePayload(TypedDict):
    playerName: str
    uuid: str
    latency: int


class OnMapDataPayload(TypedDict, total=False):
    mapId: int
    scale: int
    trackingPosition: bool
    locked: bool
    icons: list[MapIcon]
    columnsUpdated: int
    rowsUpdated: int
    mapColumnX: int
    mapRowZ: int
    colors: str | None


class OnTradeListPayload(TypedDict, total=False):
    windowId: int
    trades: list[JsonValue]
    villagerInfo: JsonObject


class OnTitlePayload(TypedDict, total=False):
    action: int
    titleText: str
    subtitleText: str
    actionBarText: str
    fadeIn: int
    stay: int
    fadeOut: int
    json: str


class OnEntityEquipmentPayload(TypedDict, total=False):
    entity: Entity
    slot: int
    item: Item | None


class OnEntityEffectPayload(TypedDict, total=False):
    entity: Entity
    effect: str
    amplifier: int
    duration: int
    flags: int


class OnScoreboardObjectivePayload(TypedDict, total=False):
    objectiveName: str
    mode: int
    objectiveValue: str
    type: int
    json: str
    numberFormat: int


class OnUpdateScorePayload(TypedDict, total=False):
    entityName: str
    action: int
    objectiveName: str
    objectiveDisplayName: str
    value: int
    numberFormat: int


class OnInventoryUpdatePayload(TypedDict):
    inventoryId: int


class OnInventoryOpenPayload(TypedDict):
    inventoryId: int


class OnInventoryClosePayload(TypedDict):
    inventoryId: int


class OnPlayerJoinPayload(TypedDict):
    uuid: str
    name: str


class OnPlayerLeavePayload(TypedDict, total=False):
    uuid: str
    name: str | None


class OnEntityHealthPayload(TypedDict, total=False):
    entity: Entity
    health: float


class OnPlayerStatusPayload(TypedDict):
    statusId: int


class OnNetworkPacketPayload(TypedDict, total=False):
    packetID: int
    data: str
    isLogin: bool
    isInbound: bool


class OnEntityMetadataPayload(TypedDict):
    entity: Entity
    metadata: JsonObject


MccEventName = Literal[
    "OnGameJoined",
    "OnWsConnectionClose",
    "OnWsCommandResponse",
    "OnMccCommandResponse",
    "OnChatPrivate",
    "OnChatPublic",
    "OnTeleportRequest",
    "OnChatRaw",
    "OnDisconnect",
    "OnBlockBreakAnimation",
    "OnEntityAnimation",
    "OnPlayerProperty",
    "OnServerTpsUpdate",
    "OnTimeUpdate",
    "OnEntityMove",
    "OnInternalCommand",
    "OnEntitySpawn",
    "OnEntityDespawn",
    "OnHeldItemChange",
    "OnHealthUpdate",
    "OnExplosion",
    "OnSetExperience",
    "OnGamemodeUpdate",
    "OnLatencyUpdate",
    "OnMapData",
    "OnTradeList",
    "OnTitle",
    "OnEntityEquipment",
    "OnEntityEffect",
    "OnScoreboardObjective",
    "OnUpdateScore",
    "OnInventoryUpdate",
    "OnInventoryOpen",
    "OnInventoryClose",
    "OnPlayerJoin",
    "OnPlayerLeave",
    "OnDeath",
    "OnRespawn",
    "OnEntityHealth",
    "OnEntityMetadata",
    "OnPlayerStatus",
    "OnNetworkPacket",
]

MCC_EVENT_PAYLOAD_TYPES: dict[str, type | None] = {
    "OnGameJoined": None,
    "OnWsConnectionClose": None,
    "OnWsCommandResponse": OnWsCommandResponsePayload,
    "OnMccCommandResponse": OnMccCommandResponsePayload,
    "OnChatPrivate": OnChatPrivatePayload,
    "OnChatPublic": OnChatPublicPayload,
    "OnTeleportRequest": OnTeleportRequestPayload,
    "OnChatRaw": OnChatRawPayload,
    "OnDisconnect": OnDisconnectPayload,
    "OnBlockBreakAnimation": OnBlockBreakAnimationPayload,
    "OnEntityAnimation": OnEntityAnimationPayload,
    "OnPlayerProperty": dict,
    "OnServerTpsUpdate": OnServerTpsUpdatePayload,
    "OnTimeUpdate": OnTimeUpdatePayload,
    "OnEntityMove": Entity,
    "OnInternalCommand": OnInternalCommandPayload,
    "OnEntitySpawn": Entity,
    "OnEntityDespawn": Entity,
    "OnHeldItemChange": OnHeldItemChangePayload,
    "OnHealthUpdate": OnHealthUpdatePayload,
    "OnExplosion": OnExplosionPayload,
    "OnSetExperience": OnSetExperiencePayload,
    "OnGamemodeUpdate": OnGamemodeUpdatePayload,
    "OnLatencyUpdate": OnLatencyUpdatePayload,
    "OnMapData": OnMapDataPayload,
    "OnTradeList": OnTradeListPayload,
    "OnTitle": OnTitlePayload,
    "OnEntityEquipment": OnEntityEquipmentPayload,
    "OnEntityEffect": OnEntityEffectPayload,
    "OnScoreboardObjective": OnScoreboardObjectivePayload,
    "OnUpdateScore": OnUpdateScorePayload,
    "OnInventoryUpdate": OnInventoryUpdatePayload,
    "OnInventoryOpen": OnInventoryOpenPayload,
    "OnInventoryClose": OnInventoryClosePayload,
    "OnPlayerJoin": OnPlayerJoinPayload,
    "OnPlayerLeave": OnPlayerLeavePayload,
    "OnDeath": None,
    "OnRespawn": None,
    "OnEntityHealth": OnEntityHealthPayload,
    "OnEntityMetadata": OnEntityMetadataPayload,
    "OnPlayerStatus": OnPlayerStatusPayload,
    "OnNetworkPacket": OnNetworkPacketPayload,
}
