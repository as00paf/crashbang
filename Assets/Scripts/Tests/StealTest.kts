// TEST Steal (Test_Steal, doubles): the gunner (pad 2) steals Racer_1's GT: both riders of the duo go, with their looks,
// and the player's rocket stays where it was, under Racer_1. Then Racer_1, an AI, paced beside the player, steals its GT
// back by itself: the duo falls, gets on the rocket again and pad 1 still steers it.
// Input: Scenarios/steal.jsonl (pad 2 tackles at frame 60, pad 1 steers right from frame 660).
// Events in: gt.stolen, gt.knocked_off.
// @param checkAt: Float = 13.0

var t = 0f
var started = false
var done = false
val thieves = ArrayList<String>()
val knocked = ArrayList<String>()
val fails = ArrayList<String>()
var checkIn = -1f
var xBefore = 0f
var player: ScriptEntity? = null
var racer: ScriptEntity? = null
var rocket: ScriptEntity? = null           // the player's GT at the start, the racer's
var blue: ScriptEntity? = null

fun part(ctx: ScriptContext, name: String, of: ScriptEntity?) = ctx.scene.findAll(name).firstOrNull { it.parent?.id == of?.id }

fun check(ctx: ScriptContext, what: String, swapped: Boolean) {
    val mine = if (swapped) blue else rocket
    val theirs = if (swapped) rocket else blue
    if (mine?.parent?.name != "Player" || theirs?.parent?.name != "Racer_1") fails.add("$what: the player sits on the GT of ${mine?.parent?.name}")
    val cone = ctx.scene.find("Rocket_Cone")
    if (cone?.active != true || cone.parent?.name != (if (swapped) "Racer_1" else "Player")) fails.add("$what: the rocket's cone is on ${cone?.parent?.name}")
    for (n in listOf("Rider", "Gunner", "GunnerHelmet", "Viking_HornL")) if (part(ctx, n, player)?.active != true) fails.add("$what: the player lost $n")
    val body = theirs?.getComponent(ScriptMaterial::class)?.color
    if (swapped && (body == null || body.x < 0.8f || body.y > 0.3f)) fails.add("$what: the rocket should stay red: $body")
}

onCreate { ctx ->
    ctx.saves.data["mode"] = "doubles"
    ctx.saves.data["looks"] = hashMapOf<String, Any?>("paint" to 2, "trim" to 0, "jacket" to 3, "shape" to 1, "helmet" to 6, "hat" to 2)
    player = ctx.scene.find("Player")
    racer = ctx.scene.find("Racer_1")
    rocket = part(ctx, "Body", player)
    blue = part(ctx, "Body", racer)
    ctx.events.on("gt.stolen") { m -> thieves.add((m as Map<*, *>)["thief"].toString()); checkIn = 2.4f }
    ctx.events.on("gt.knocked_off") { n -> knocked.add(n.toString()) }
}

onUpdate { ctx, dt ->
    t += dt
    if (!started) { started = true; ctx.events.emit("looks.changed", "test") }
    if (checkIn > 0f) {
        checkIn -= dt
        if (checkIn <= 0f) {
            check(ctx, "steal ${thieves.size} by ${thieves.last()}", thieves.size == 1)
            if (thieves.size == 1) ctx.events.emit("gt.pace", mapOf("racer" to "Racer_1", "target" to "Player", "dx" to 2.4f, "dz" to 0f))
            xBefore = player!!.transform.position.x
        }
    }
    if (done || t < (ctx.properties["checkAt"]?.toFloatOrNull() ?: 13f)) return@onUpdate
    done = true
    val x = player!!.transform.position.x
    if (thieves != listOf("Player", "Racer_1")) fails.add("thieves $thieves (want the player, then the AI)")
    if (knocked != listOf("Racer_1", "Player")) fails.add("thrown off $knocked")
    if (x < xBefore + 1f) fails.add("pad 1 steers right after the steal: x %.1f to %.1f".format(xBefore, x))
    if (fails.isEmpty()) ctx.log.info("TEST Steal: PASS thieves $thieves, the duo steers from x %.1f to %.1f".format(xBefore, x))
    else fails.forEach { ctx.log.error("TEST Steal: FAIL $it") }
}
