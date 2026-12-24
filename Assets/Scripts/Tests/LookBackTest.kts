// TEST LookBack (CB-20), in any scene with a race camera. It only watches; the timeline holds and lets go of cb.look_back.
// - `settle` s after a press the camera must have gone round to the other side of whom it follows ("PASS held by <whom>"),
//   and `settle` s after letting go back again ("PASS let go by <whom>").
// - Doubles: either gamepad turns the shared view; the keyboard, which nobody rides with there, must not ("PASS keyboard ignored").
// - Online a timeline plays on the host only: every client holds by itself, by event, `after` s into the race. While the host
//   holds, the others must keep their view ("PASS client <n> untouched by the host").
// Events in: race.state. Events out: camera.look_back (Boolean, clients only).
// @param settle: Float = 0.4
// @param after: Float = 6.0

var hold = ""
var before = ""
var since = 0f
var checked = true
var from = Vector3f()                // where the camera stood when it was pressed or let go
var last = Vector3f()                // and in the frame before this one
var racing = false
var raceT = 0f
var byEvent = false
var untouched = false

fun prop(ctx: ScriptContext, name: String) = ctx.properties[name]!!.toFloat()
fun duo(ctx: ScriptContext) = !ctx.net.isOnline &&
    (ctx.saves.data["mode"] == "doubles" || (ctx.saves.data["mode"] == "standing" && ctx.saves.data["duo"] == true))

fun role(ctx: ScriptContext): String {
    if (!ctx.net.isOnline) return "the player"
    val crews = (ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*> ?: return "nobody"
    val crew = crews.map { c -> (c as List<*>).map { (it as Number).toInt() } }.firstOrNull { ctx.net.localPlayer.id in it }
    return if (crew?.indexOf(ctx.net.localPlayer.id) == 1) "the gunner" else "the pilot"
}

fun holder(ctx: ScriptContext) = when {
    duo(ctx) && ctx.input.player(0).isActionDown("cb.look_back") -> "pad 1"
    duo(ctx) && ctx.input.player(1).isActionDown("cb.look_back") -> "pad 2"
    byEvent || ctx.input.isActionDown("cb.look_back") -> if (duo(ctx)) "keyboard" else role(ctx)
    else -> ""
}

// Where the camera stands from whom it follows, seen from above.
fun offset(ctx: ScriptContext): Vector3f {
    val cam = ctx.scene.find("Camera")!!
    val o = Vector3f(cam.transform.position)
    cam.getComponent(ScriptFollowCamera::class)!!.target?.transform?.position?.let { o.sub(it) }
    o.y = 0f
    return o
}

// How far up the run the camera stands from whom it follows: above 0 behind them, below 0 before them.
fun behind(ctx: ScriptContext) = offset(ctx).z

onCreate { ctx -> ctx.events.on("race.state") { s -> if (s == "racing") racing = true } }

onUpdate { ctx, dt ->
    if (racing) raceT += dt
    if (ctx.net.isOnline && !ctx.net.isHost) {
        val want = raceT > prop(ctx, "after") && raceT < prop(ctx, "after") + 1.5f
        if (want != byEvent) { byEvent = want; ctx.events.emit("camera.look_back", want) }
        if (ctx.net.shared["test.look_back"] == true && !untouched && hold == "") {
            untouched = true
            val d = behind(ctx)
            val me = ctx.net.localPlayer.id
            if (d > 2f) ctx.log.info("TEST LookBack: PASS client $me untouched by the host")
            else ctx.log.error("TEST LookBack: FAIL the host looks back and client $me's camera is %.1f m behind".format(d))
        }
    }
    val now = holder(ctx)
    if (now != hold) { before = hold; hold = now; since = 0f; checked = false; from = last }
    last = offset(ctx)
    since += dt
    if (checked || since < prop(ctx, "settle")) return@onUpdate
    checked = true
    val front = hold != "" && hold != "keyboard"
    val round = Math.toDegrees(from.angle(last).toDouble())
    val what = when { hold == "keyboard" -> "keyboard ignored"; front -> "held by $hold"; else -> "let go by $before" }
    val turns = front || (hold == "" && before != "keyboard")
    if (if (turns) round > 120 else round < 60) ctx.log.info("TEST LookBack: PASS $what, the camera went %.0f degrees round".format(round))
    else ctx.log.error("TEST LookBack: FAIL $what, the camera went %.0f degrees round".format(round))
    if (ctx.net.isHost && front) ctx.net.shared["test.look_back"] = true
}
