// The online session's menu (CB-6), on the Online page of Title: host or join (a code, or an address on the same
// network), then the lobby. The lobby page shows on every player's screen: the code, the mode, the mountain, who is in.
// The host picks the mode and the mountain and starts; the race scene loads for everyone (ctx.net.loadScene) and
// NetRace.kts takes over there. After a race the host brings everyone back here (Title.kts opens the lobby).
// Leaving the lobby page leaves the game (the host's leaving ends it for everyone). A failed join, a full or started
// game and a lost host show a message on the Online page.
// Shared state (the host writes): "lobby" {mode, mountain}; at the start "match" {mode, mountain, crews}: crews is a
// list of GTs, each the player ids on it; crew i rides Net_<i+1>. "go", "results" and "standing" are NetRace's.
// Duos: two to a GT, pilot and gunner; the Seat button moves this player to the next free seat.
// Player data (each player writes their own): "seat" (duos), "name" (the leaderboard name: the engine's own is the computer's user
// name), "looks" (GtLooks.kts).
// Events in: ui.clicked, ui.text_submitted, title.page, net.*. Events out: menu.show (Map page[, focus]), music.leave (seconds).
// `scene.<mountain>` properties replace a mountain's scene (the game tests' copies).
// @param maxPlayers: Int = 16
// @param scene.bluebird: String =
// @param scene.standing: String =
// @param seed: Int = 0

val mountains = listOf("bluebird" to "Bluebird", "greyrock" to "Greyrock", "yellowpine" to "Yellowpine",
    "frostbite" to "Frostbite", "crashbang" to "CrashBang")
// mode -> most GTs, players per GT
val modes = linkedMapOf("trial" to (8 to 1), "standing" to (16 to 1), "duos" to (8 to 2))
var page = "Main"
var handlers = false
var goTo = ""                   // the host: the scene to open for everyone once the music is out
var goIn = 0f
var matchBefore: Any? = null    // the match of the race before, still in the shared state
var hostedFor = 0f              // the service gives the code; asleep, it takes up to a minute

fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)
fun ui(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiElement::class)
fun label(ctx: ScriptContext, name: String, key: String, args: List<String> = listOf()) {
    ctx.scene.find(name)?.getComponent(ScriptUiButton::class)?.let { it.labelKey = key; it.labelArgs = args }
}

fun lobby(ctx: ScriptContext) = ctx.net.shared["lobby"] as? Map<*, *>
fun mode(ctx: ScriptContext) = lobby(ctx)?.get("mode")?.toString() ?: "trial"
fun mountain(ctx: ScriptContext) = lobby(ctx)?.get("mountain")?.toString() ?: "bluebird"

// The mountains this player may host: the ones they unlocked, Bluebird Bowl always.
fun open(ctx: ScriptContext): List<String> {
    val unlocked = (ctx.saves.data["unlocked"] as? List<*>)?.map { it.toString() } ?: listOf()
    return mountains.map { it.first }.filter { it == "bluebird" || it in unlocked }
}

fun message(ctx: ScriptContext, key: String, args: List<String> = listOf()) {
    text(ctx, "OnlineMessage")?.let { it.key = key; it.args = args; it.visible = key.isNotEmpty() }
    if (key.isNotEmpty()) ctx.log.info("Online: message $key")
}

// The engine gives its reasons as English sentences: the game's own text for each one it knows.
fun reasonKey(reason: String): String {
    val r = reason.lowercase()
    return when {
        "full" in r -> "online.full"
        "accepting" in r -> "online.started"
        "forward" in r || "reach" in r -> "online.unreachable"
        "code" in r || "no game" in r -> "online.bad_code"
        "version" in r || "protocol" in r -> "online.version"
        "host left" in r -> "online.host_left"
        else -> "online.lost"
    }
}

fun reason(e: Any?) = (e as? Map<*, *>)?.get("reason")?.toString() ?: ""

fun publishMe(ctx: ScriptContext) {
    ctx.net.setPlayerData("name", ctx.leaderboards.name.take(16))
    (ctx.saves.data["looks"] as? Map<*, *>)?.let { looks ->
        ctx.net.setPlayerData("looks", looks.entries.associate { it.key.toString() to it.value })
    }
}

fun setLobby(ctx: ScriptContext, mode: String, mountain: String) {
    ctx.net.shared["lobby"] = mapOf("mode" to mode, "mountain" to mountain)
}

fun playerName(p: ScriptNetPlayer) = (p.data["name"]?.toString() ?: "Player ${p.id + 1}").take(16)

// Duos: player id -> seat (GT * 2, plus 1 for the gunner). Each player's own choice ("seat" in their player data) if it
// is free, in join order; the others fill the first free ones. Every game works out the same.
fun seats(ctx: ScriptContext): Map<Int, Int> {
    val out = LinkedHashMap<Int, Int>()
    for (p in ctx.net.players) (p.data["seat"] as? Number)?.toInt()?.let { if (it in 0..15 && it !in out.values) out[p.id] = it }
    for (p in ctx.net.players) if (p.id !in out) out[p.id] = (0..15).first { it !in out.values }
    return out
}

fun nextSeat(ctx: ScriptContext) {
    val s = seats(ctx)
    val mine = s[ctx.net.localPlayer.id] ?: return
    val count = 2 * ctx.net.players.size.coerceIn(2, 8)
    val next = (1..count).map { (mine + it) % count }.firstOrNull { it !in s.values } ?: return
    ctx.net.setPlayerData("seat", next)
}

// The crews of the next match: in join order, or by seat in duos (the pilot first; a gunner without a pilot pilots).
fun crews(ctx: ScriptContext): List<List<Int>> {
    if (mode(ctx) != "duos") return ctx.net.players.map { listOf(it.id) }
    return seats(ctx).entries.groupBy { it.value / 2 }.toSortedMap().values.map { c -> c.sortedBy { it.value }.map { it.key } }
}

// Why the host cannot start yet (a string key), or null.
fun blocked(ctx: ScriptContext): Pair<String, List<String>>? {
    val c = crews(ctx)
    val most = modes.getValue(mode(ctx)).first
    return when {
        ctx.net.players.size < 2 -> "lobby.need_players" to listOf()
        c.size < 2 -> "lobby.need_gts" to listOf()
        c.size > most -> "lobby.too_many" to listOf(most.toString())
        else -> null
    }
}

fun start(ctx: ScriptContext) {
    if (goTo.isNotEmpty() || !ctx.net.isHost || !ctx.net.isOnline || blocked(ctx) != null) return
    val m = mountain(ctx)
    val place = if (mode(ctx) == "trial") m else "standing"
    val scene = ctx.properties["scene.$place"]?.takeIf { it.isNotEmpty() }
        ?: mountains.firstOrNull { it.first == place }?.second ?: "LastStanding"
    ctx.net.acceptingPlayers = false
    ctx.net.shared["go"] = null
    ctx.net.shared["results"] = null
    ctx.net.shared["standing"] = null
    ctx.net.shared["match"] = mapOf("mode" to mode(ctx), "mountain" to m, "crews" to crews(ctx),
        // The slope every game builds (Slope.kts): `seed`, for a test, or with 0 a new one each match.
        "seed" to (ctx.properties["seed"]?.toIntOrNull()?.takeIf { it != 0 } ?: (System.nanoTime() / 1000L % 1000000000L).toInt()))
    ctx.log.info("Online: start ${mode(ctx)} on $scene, crews ${crews(ctx)}")
    goTo = scene
    goIn = 0.4f
}

fun refresh(ctx: ScriptContext) {
    if (page != "Lobby") return
    val host = ctx.net.isHost
    val code = ctx.net.code
    text(ctx, "LobbyCode")?.let {
        when {
            !host -> { it.key = "lobby.joined"; it.args = listOf(ctx.net.players.firstOrNull()?.let { p -> playerName(p) } ?: "") }
            code != null -> { it.key = "lobby.code"; it.args = listOf(code) }
            else -> { it.key = if (hostedFor < 60f) "lobby.asking" else "lobby.address"; it.args = listOf(ctx.net.addresses.firstOrNull() ?: "-") }
        }
    }
    label(ctx, "LobbyModeButton", "lobby.mode_${mode(ctx)}")
    val trial = mode(ctx) == "trial"             // Last One Standing has its own slope
    label(ctx, "LobbyMountainButton", "lobby.mountain", listOf("@mountain.${if (trial) mountain(ctx) else "standing"}"))
    val duos = mode(ctx) == "duos"
    val seats = if (duos) seats(ctx) else mapOf()
    // A seat once given stays this player's when the others move.
    if (duos && ctx.net.localPlayer.data["seat"] == null) seats[ctx.net.localPlayer.id]?.let { ctx.net.setPlayerData("seat", it) }
    fun seatArgs(id: Int) = seats[id]?.let { listOf((it / 2 + 1).toString(), if (it % 2 == 0) "@lobby.pilot" else "@lobby.gunner") } ?: listOf("-", "-")
    ui(ctx, "LobbyMountainButton")?.visible = !duos
    ui(ctx, "LobbySeatButton")?.visible = duos
    if (duos) label(ctx, "LobbySeatButton", "lobby.seat", seatArgs(ctx.net.localPlayer.id))
    for (b in listOf("LobbyModeButton", "LobbyMountainButton")) ui(ctx, b)?.interactable = host && (trial || b == "LobbyModeButton")
    val why = blocked(ctx)
    ui(ctx, "LobbyStartButton")?.interactable = host && why == null
    label(ctx, "LobbyStartButton", if (host) "lobby.start" else "lobby.wait_host")
    text(ctx, "LobbyStatus")?.let {
        it.key = if (why != null) why.first else "lobby.players"
        it.args = if (why != null) why.second else listOf(ctx.net.players.size.toString())
    }
    val players = if (duos) ctx.net.players.sortedBy { seats[it.id] } else ctx.net.players
    for (i in 1..16) {
        val t = text(ctx, "LobbyPlayer$i") ?: continue
        val p = players.getOrNull(i - 1)
        t.visible = p != null
        if (p != null) {
            t.key = if (duos) "lobby.player_seat" else if (p.isHost) "lobby.player_host" else "lobby.player"
            t.args = if (duos) seatArgs(p.id) + playerName(p) else listOf(playerName(p), p.pingMs.toString())
            t.color = if (p.isLocal) Vector4f(1f, 0.78f, 0.17f, 1f) else Vector4f(1f, 1f, 1f, 1f)
        }
    }
}

fun showLobby(ctx: ScriptContext) {
    message(ctx, "")
    ctx.events.emit("menu.show", mapOf("page" to "Lobby", "focus" to if (ctx.net.isHost) "LobbyModeButton" else "LobbyLeaveButton"))
}

fun showOnline(ctx: ScriptContext, key: String) {
    if (page != "Online") ctx.events.emit("menu.show", mapOf("page" to "Online"))
    message(ctx, key)
}

fun host(ctx: ScriptContext) {
    if (ctx.net.status == "joining") return
    message(ctx, "online.hosting")
    val most = ctx.properties["maxPlayers"]?.toIntOrNull() ?: 16
    if (!ctx.net.host(mapOf("maxPlayers" to most, "visibility" to "code", "name" to ctx.leaderboards.name)))
        message(ctx, "online.host_failed")
}

// A code such as 7KQ2MX (spaces and case do not matter), or an address such as 192.168.1.20.
fun join(ctx: ScriptContext) {
    val typed = ctx.scene.find("CodeInput")?.getComponent(ScriptUiTextInput::class)?.text?.trim() ?: ""
    if (typed.isEmpty()) { message(ctx, "online.type_code"); ui(ctx, "CodeInput")?.focus(); return }
    if (ctx.net.status == "joining") return
    message(ctx, "online.joining")
    val address = '.' in typed || ':' in typed
    val ok = if (address) ctx.net.joinAddress(typed) else ctx.net.join(typed)
    if (!ok) message(ctx, if (address) "online.bad_address" else "online.bad_code")
}

onCreate { ctx ->
    matchBefore = if (ctx.net.isOnline) ctx.net.shared["match"] else null
    ctx.events.on("title.page") { m ->
        val next = (m as? Map<*, *>)?.get("page")?.toString() ?: return@on
        val before = page
        page = next
        if (next == "Online" && before == "Play") message(ctx, "")
        // Every way out of the lobby, or of a join under way, leaves the game.
        if (next != "Lobby" && before == "Lobby" && ctx.net.isOnline) ctx.net.leave()
        if (next == "Play" && ctx.net.status == "joining") ctx.net.leave()
        if (next == "Lobby") refresh(ctx)
    }
    ctx.events.on("net.hosted") { _ ->
        hostedFor = 0f
        setLobby(ctx, "trial", "bluebird")
        publishMe(ctx)
        showLobby(ctx)
    }
    ctx.events.on("net.connected") { _ -> publishMe(ctx); showLobby(ctx) }
    ctx.events.on("net.failed") { e -> showOnline(ctx, reasonKey(reason(e))); ctx.log.info("Online: failed: ${reason(e)}") }
    ctx.events.on("net.disconnected") { e -> showOnline(ctx, reasonKey(reason(e))); ctx.log.info("Online: disconnected: ${reason(e)}") }
    for (n in listOf("net.code", "net.playerJoined", "net.playerLeft", "net.playerChanged", "net.shared"))
        ctx.events.on(n) { _ -> refresh(ctx) }
    ctx.events.on("ui.text_submitted") { e -> if ((e as? ScriptUiTextSubmit)?.entity?.name == "CodeInput") join(ctx) }
    ctx.events.on("ui.clicked") { click ->
        when ((click as ScriptUiClick).entity.name) {
            "HostButton" -> host(ctx)
            "JoinButton" -> join(ctx)
            "LobbyModeButton" -> if (ctx.net.isHost) {
                val keys = modes.keys.toList()
                setLobby(ctx, keys[(keys.indexOf(mode(ctx)) + 1) % keys.size], mountain(ctx))
                refresh(ctx)
            }
            "LobbyMountainButton" -> if (ctx.net.isHost && mode(ctx) == "trial") {
                val list = open(ctx)
                setLobby(ctx, mode(ctx), list[(list.indexOf(mountain(ctx)) + 1) % list.size])
                refresh(ctx)
            }
            "LobbySeatButton" -> { nextSeat(ctx); refresh(ctx) }
            "LobbyStartButton" -> start(ctx)
        }
    }
    // Back from a race: Title.kts opens the lobby page; let new players in again.
    if (ctx.net.isOnline && ctx.net.isHost) ctx.net.acceptingPlayers = true
}

var pingIn = 1f
onUpdate { ctx, dt ->
    // A new match: every game fades its music out while the host waits to open the race.
    val match = if (ctx.net.isOnline) ctx.net.shared["match"] else null
    if (match != matchBefore) { matchBefore = match; if (match != null) ctx.events.emit("music.leave", 0.4f) }
    if (goTo.isNotEmpty()) {
        goIn -= dt
        if (goIn <= 0f) { val scene = goTo; goTo = ""; if (!ctx.net.isHost || !ctx.net.loadScene(scene)) message(ctx, "online.lost") }
    }
    hostedFor += dt
    // Why the last race ended (NetRace.kts): Title.kts opened the Online page for it.
    ctx.saves.data["net.notice"]?.toString()?.let { ctx.saves.data["net.notice"] = null; showOnline(ctx, it) }
    pingIn -= dt
    if (pingIn <= 0f) { pingIn = 1f; refresh(ctx) }     // the pings
}
