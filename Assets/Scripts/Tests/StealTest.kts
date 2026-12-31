// TEST Steal (Test_Steal, doubles): the gunner (pad 2) steals Racer_1's GT: both riders of the duo go, with their looks,
// and the player's rocket stays where it was, under Racer_1. Then Racer_1, an AI, paced beside the player, steals its GT
// back by itself: the duo falls and is on foot: the gunner's pad (held all along) does not move them, pad 1 runs them to
// the rocket, and then steers it.
// Input: Scenarios/steal.jsonl (pad 2 tackles at frame 60, pad 1 runs from frame 700 and steers right from frame 860).
// Events in: gt.stolen, gt.knocked_off.
// @param checkAt: Float = 16.0

var t = 0f
var started = false
var done = false
val thieves = ArrayList<String>()
val knocked = ArrayList<String>()
val fails = ArrayList<String>()
var checkIn = -1f
var xBefore = 0f
var fellAt = -1f
var backAt = -1f                    // when the duo sat on a GT again
var player: ScriptEntity? = null
var racer: ScriptEntity? = null
var rocket: ScriptEntity? = null           // the player's GT at the start, the racer's
var blue: ScriptEntity? = null

fun part(ctx: ScriptContext, name: String, of: ScriptEntity?) = ctx.scene.findAll(name).firstOrNull { it.parent?.id == of?.id }

fun check(ctx: ScriptContext, what: String, swapped: Boolean) {
    val mine = if (swapped) blue else rocket
    val theirs = if (swapped) rocket else blue
    if (mine?.parent?.name != "Player" || theirs?.parent?.name != "Racer_1") fails.add("$what: the player sits on the GT of ${mine?.parent?.name}")
    val cone = part(ctx, "Rocket_Nose", if (swapped) racer else player)
    if (cone?.active != true) fails.add("$what: the rocket's nose is not on ${if (swapped) "Racer_1" else "Player"}")
    if (part(ctx, "Shark_Nose", if (swapped) player else racer)?.active != true) fails.add("$what: the racer's shark nose is not on ${if (swapped) "Player" else "Racer_1"}")
    // A mixed sled (CB-35): Retro's seat and the Comet's skis go with the Rocket.
    for (n in listOf("Rocket_Trim", "Retro_Seat", "Retro_Pads", "Comet_Ski", "Comet_RunnerL")) if (part(ctx, n, rocket?.parent)?.active != true) fails.add("$what: the mixed sled lost $n")
    if (part(ctx, "Ski", rocket?.parent)?.active == true) fails.add("$what: the mixed sled has two front skis")
    val steers = part(ctx, "Rocket_Steer", if (swapped) racer else player)?.transform?.position
    if (steers == null || steers.z !in 0.5f..0.55f) fails.add("$what: the rocket's yoke stands at $steers")
    for ((n, of) in listOf("Rider" to player, "Gunner" to player, "Viking_HornL" to part(ctx, "Rider", player), "Hat" to part(ctx, "Gunner", player))) if (part(ctx, n, of)?.active != true) fails.add("$what: the player lost $n")
    val body = theirs?.getComponent(ScriptMaterial::class)?.color
    if (swapped && (body == null || body.x < 0.8f || body.y > 0.3f)) fails.add("$what: the rocket should stay red: $body")
}

onCreate { ctx ->
    ctx.saves.data["mode"] = "doubles"
    ctx.saves.data["looks"] = hashMapOf<String, Any?>("paint" to 2, "trim" to 0, "shape" to 1, "seat" to 3, "skis" to 4, "helmet" to 6, "hat" to 2)
    player = ctx.scene.find("Player")
    racer = ctx.scene.find("Racer_1")
    rocket = part(ctx, "Body", player)
    blue = part(ctx, "Body", racer)
    ctx.events.on("gt.stolen") { m -> thieves.add((m as Map<*, *>)["thief"].toString()); checkIn = 2.4f }
    ctx.events.on("gt.seated") { m -> if ((m as Map<*, *>)["racer"] == "Player") backAt = t }
    ctx.events.on("gt.knocked_off") { n -> knocked.add(n.toString()); if (n == "Player") fellAt = t }
}

onUpdate { ctx, dt ->
    t += dt
    if (!started) { started = true; ctx.events.emit("looks.changed", "test") }
    if (checkIn > 0f) {
        checkIn -= dt
        if (checkIn <= 0f) {
            check(ctx, "steal ${thieves.size} by ${thieves.last()}", thieves.size == 1)
            if (thieves.size == 1) ctx.events.emit("gt.pace", mapOf("racer" to "Racer_1", "target" to "Player", "dx" to 2.4f, "dz" to 0f))
        }
    }
    if (fellAt > 0f && t > fellAt + 1f) {              // out of arm's reach: they have to run
        fellAt = -1f
        ctx.events.emit("gt.pace", mapOf("racer" to "Racer_1", "target" to ""))        // and the thief out of the way
        val r = racer!!.transform.position
        racer!!.getComponent(ScriptRigidBody::class)!!.teleport(Vector3f(-14f, r.y + 0.3f, r.z), null)
        val p = player!!.transform.position
        player!!.getComponent(ScriptRigidBody::class)!!.teleport(Vector3f(p.x, p.y - 0.8f, p.z - 6f), null)
    }
    if (t < 14.3f) xBefore = player!!.transform.position.x
    if (done || t < (ctx.properties["checkAt"]?.toFloatOrNull() ?: 16f)) return@onUpdate
    done = true
    val x = player!!.transform.position.x
    if (thieves != listOf("Player", "Racer_1")) fails.add("thieves $thieves (want the player, then the AI)")
    if (knocked != listOf("Racer_1", "Player")) fails.add("thrown off $knocked")
    if (backAt < 11.6f || backAt > 14.3f) fails.add("pad 1 runs the duo to its GT, only pad 1: back at %.1f s".format(backAt))
    if (x < xBefore + 1f) fails.add("pad 1 steers right after the steal: x %.1f to %.1f".format(xBefore, x))
    if (fails.isEmpty()) ctx.log.info("TEST Steal: PASS thieves $thieves, the duo steers from x %.1f to %.1f".format(xBefore, x))
    else fails.forEach { ctx.log.error("TEST Steal: FAIL $it") }
}
