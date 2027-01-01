// TEST NetLobby (Test_NetLobby, a copy of Title; Tools/net_test.sh runs it with clients): on every game of the session
// the lobby opens by itself once the session is up, lists every player, and only the host may start. Then the host's
// input starts the race (Test_NetRace); back from it the lobby shows again, and the run ends with
//   TEST NetLobby: PASS ... / TEST NetReturn: PASS back in the lobby with n players
// Two copies of the exported game (docs/testing/CB-6.md) cannot type: this script fills the code box of the Online page
// with the property `type`: an address, or "code": the code the last host here got (kept in the save slot net_code).
// Events in: title.page.
// @param type: String = 127.0.0.1

var page = ""
var t = 0f
var checked = false

fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)
fun ui(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiElement::class)

onCreate { ctx -> ctx.events.on("title.page") { m -> page = (m as? Map<*, *>)?.get("page").toString() } }

// Everyone wears something else: NetRaceTest looks for it on every game (player id -> the kid, hat 1 to 3, helmet colour, a mixed sled).
var dressed = false
fun dress(ctx: ScriptContext) {
    if (dressed || !ctx.net.isOnline || page != "Lobby") return
    dressed = true
    val id = ctx.net.localPlayer.id
    ctx.net.setPlayerData("looks", mapOf("paint" to id % 7, "kid" to (id + 6) % 10, "hat" to 1 + id % 3, "helmet" to 1 + (id + 1) % 7, "gear" to 1 + id % 3, "steering" to (id + 2) % 5, "seat" to 1 + id % 4, "nose" to id % 3, "skis" to 3 + id % 2, "frame" to id % 2))
}

var typed = false
var codeKept = false

var lastCode: String? = null
fun typeCode(ctx: ScriptContext) {
    if (ctx.net.code != lastCode) { lastCode = ctx.net.code; ctx.log.info("NetLobbyTest: code ${if (lastCode == null) "gone" else "there"}") }
    if (!codeKept && ctx.net.isHost && ctx.net.isOnline && ctx.net.code != null) {
        codeKept = true
        ctx.saves.data["net.code"] = ctx.net.code
        ctx.saves.save("net_code")
    }
    if (page != "Online" || ctx.net.status != "offline") { typed = false; return }
    if (typed) return
    typed = true
    var what = ctx.properties["type"] ?: "127.0.0.1"
    if (what == "code") {
        ctx.saves.load("net_code")
        what = ctx.saves.data["net.code"]?.toString() ?: "127.0.0.1"
    }
    ctx.scene.find("CodeInput")?.getComponent(ScriptUiTextInput::class)?.text = what
}

onUpdate { ctx, dt ->
    typeCode(ctx)
    dress(ctx)
    t += dt
    if (ctx.net.players.size < 2) t = 0f
    if (checked || t < 1.8f) return@onUpdate
    checked = true
    val n = ctx.net.players.size
    val rows = (1..16).count { text(ctx, "LobbyPlayer$it")?.visible == true }
    val back = ctx.saves.data["net.test"] == true
    ctx.saves.data["net.test"] = true
    val start = ui(ctx, "LobbyStartButton")?.interactable
    val named = ctx.net.players.all { it.data["name"] != null }
    val ok = page == "Lobby" && ui(ctx, "LobbyPanel")?.visible == true && rows == n && n >= 2 && named &&
        start == ctx.net.isHost
    val name = if (back) "NetReturn" else "NetLobby"
    val what = if (back) "back in the lobby with $n players" else "lobby with $n players, start $start"
    if (ok) ctx.log.info("TEST $name: PASS $what")
    else ctx.log.error("TEST $name: FAIL page $page, rows $rows of $n, start $start, named $named")
}
