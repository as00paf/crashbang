// The riders (CB-16): who sits on every GT, what they wear and how they move. Looks only: the rules are in GtController.kts and Brawl.kts. One entity a scene, Riders.
// A rider is a kid, a prefab of Tools/riders.py put under the GT when the scene opens: Rider (the pilot) and, in a duo, Gunner behind them. A NEW KID is a new name in
// `kidNames` and its two prefabs in `kidPrefabs`, a kid.<name> in the strings and a run of Tools/riders.py.
// - Who: the player's and their gunner's from ctx.saves.data["looks"], online from what each player sent ("looks" in their player data): kid, helmet (the colour of
//   what is on their head; 0 is the GT's paint), hat, gear (in the GT's paint). The rivals take the kids in turn, from another one on each mountain, never the player's, each with a hat colour of
//   their own; a copilot on this computer is the next kid. Online, who never chose a kid is one by their player id. The catalogue of these rows for the Garage goes into ctx.saves.data["looks.catalog"], as GtLooks.kts does for the sled's.
// - The clips are played by the kid's controller (kid_pilot, kid_copilot): numbers steer (1 left to -1 right), crouch, pace, grip (which steering they hold), for a copilot broad (1 behind a broad pilot, `broadKids`); moves by name.
//   They stay in place: this script moves the rider when they leap onto a GT, fall and run.
// - The hands hold GripL and GripR, the nearest ones: those of the GT the rider hangs under. In a steal the steering goes to the other GT with its grips (Brawl.kts).
// - The front ski, its strut and the steering turn together (CB-15) about the steering axis, which leans 40 degrees back; the parts are modelled about it.
// - On foot (CB-10, gt.on_foot): they fall, lie, stand up and run (clip fall, 1.5 s, then run by their speed), and leap on again.
// - Over the finish line the pilot cheers for a few seconds, and the first three (race.finished, `podium`) go on; in Last One Standing only the winner does.
//   There is no such clip for a copilot.
// - In a duo the copilot throws and kicks (it is their button, GtController.kts), and a kick at them rocks both.
// - The cape and the scarf's end lift with the speed (`clothLift` degrees at `clothSpeed` m/s); the pilot's cape hangs still with a copilot behind.
// - Tina's sunglasses are for posing: on the Title and in the Garage, never in a race.
// - In Time Trial the ghost has a rider too, in one pale light.
// - The Title loads every kid ahead (CB-44), so a race that puts six of them on their GTs does not stand still. Whoever leaves the Title asks `ahead.ask` and
//   leaves when this script and GtLooks.kts have answered `ahead.loaded`: a scene change stops what is still loading.
// Events out: ahead.loaded (the Title only). Events in: ahead.ask, looks.changed, net.playerChanged, net.playerLeft, racer.gone, gt.crouch (Map racer/amount), gt.on_foot, gt.seated (Map racer/at), gt.steal, gt.stolen, gt.kicked
//   (Map target/attacker), brawl.result (a kick that missed), snowball.windup (Map racer/side), snowball.thrown (another player's: Map thrower/by/ball), avalanche.caught,
//   race.racer_finished, standing.out (Map racer), race.finished (Map podium/outcome).
// @param leapSeconds: Float = 0.45
// @param cheerSeconds: Float = 5.0
// @param clothSpeed: Float = 25.0
// @param clothLift: Float = 25.0

import org.joml.Quaternionf
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.sin

val kidNames = listOf("Alex", "Mel", "Tina", "Dave", "Gab", "Fred", "Coco", "Marc", "Ben", "Phil")    // saves keep the index: new ones go at the end
// Pilot and copilot of each kid, written out in full: an export packs only the files whose whole path it finds in a script or a scene.
val kidPrefabs = listOf(
    listOf("Assets/Prefabs/Riders/alex.prefab", "Assets/Prefabs/Riders/alex_copilot.prefab"),
    listOf("Assets/Prefabs/Riders/mel.prefab", "Assets/Prefabs/Riders/mel_copilot.prefab"),
    listOf("Assets/Prefabs/Riders/tina.prefab", "Assets/Prefabs/Riders/tina_copilot.prefab"),
    listOf("Assets/Prefabs/Riders/dave.prefab", "Assets/Prefabs/Riders/dave_copilot.prefab"),
    listOf("Assets/Prefabs/Riders/gab.prefab", "Assets/Prefabs/Riders/gab_copilot.prefab"),
    listOf("Assets/Prefabs/Riders/fred.prefab", "Assets/Prefabs/Riders/fred_copilot.prefab"),
    listOf("Assets/Prefabs/Riders/coco.prefab", "Assets/Prefabs/Riders/coco_copilot.prefab"),
    listOf("Assets/Prefabs/Riders/marc.prefab", "Assets/Prefabs/Riders/marc_copilot.prefab"),
    listOf("Assets/Prefabs/Riders/ben.prefab", "Assets/Prefabs/Riders/ben_copilot.prefab"),
    listOf("Assets/Prefabs/Riders/phil.prefab", "Assets/Prefabs/Riders/phil_copilot.prefab"))
val broadKids = setOf("Phil")                                                 // a copilot holds them with the hands further apart: the number `broad` of kid_copilot
val mountains = listOf("Bluebird", "Greyrock", "Yellowpine", "Frostbite", "CrashBang", "LastStanding")          // each has other rivals
val hatNames = listOf("Helmet", "Own", "Viking", "Crown", "None")             // saves keep the index: new ones go at the end
val hatStars = listOf(0, 0, 3, 8, 0)
val gearNames = listOf("None", "Scarf", "Pack", "Cape")
val gearStars = listOf(0, 0, 2, 5)
val defaults = mapOf("kid" to 0, "paint" to 0, "trim" to 1, "helmet" to 0, "hat" to 1, "gear" to 0)
val colorNames = listOf("Yellow", "Blue", "Red", "Green", "White", "Black", "Grey", "Purple")         // GtLooks.kts
val colors = listOf(
    Vector4f(1f, 0.78f, 0.17f, 1f), Vector4f(0.18f, 0.44f, 0.85f, 1f), Vector4f(0.86f, 0.2f, 0.18f, 1f),
    Vector4f(0.2f, 0.7f, 0.3f, 1f), Vector4f(0.95f, 0.96f, 0.98f, 1f), Vector4f(0.08f, 0.09f, 0.11f, 1f),
    Vector4f(0.55f, 0.59f, 0.63f, 1f), Vector4f(0.5f, 0.36f, 0.82f, 1f))
val rivalHats = listOf(1, 2, 3, 4, 7, 0, 6, 5)                      // the rivals' hat colours in turn, the player's left out
// What shows with each hat (hatNames) and each gear. The hair is flat under what covers it, flatter still under the helmet for a kid who has HairHelmet. Tina and Marc
// have no hat of their own but a headband and ear muffs over their full hair. What hangs on a piece (the scarf's end, the cape on its clasp) is its child and shows with it.
val worn = listOf(setOf("Helmet", "HairHelmet"), setOf("Hat", "HairHat", "Goggles", "Phones"), setOf("Helmet", "Horns", "HairHelmet"), setOf("HairHat", "Crown", "CrownCap"), setOf("Hair"))
val banded = setOf("Hair", "Band", "Muffs")
val geared = listOf(setOf(), setOf("Scarf"), setOf("Pack"), setOf("CapeClasp"))
val hatColoured = setOf("Hat", "Band", "Muffs", "Helmet", "CrownCap")
val coatColoured = setOf("Scarf", "ScarfEnd", "Pack", "Cape")
val steerings = listOf("Classic", "Rocket", "Shark", "Retro", "Comet")        // the number `grip` of the controller; the GT's Grips say which

// Where the hips of the clips sit on every GT, from its middle; on foot the clips stand at their entity.
val pilotSeat = Vector3f(0f, -0.495f, -0.265f)
val gunnerSeat = Vector3f(0f, -0.495f, -0.845f)

class Kid(val body: ScriptEntity, val kid: Int, val gunner: Boolean) {
    val anim = body.getComponent(ScriptAnimator::class)
    var asked: String? = null            // a move the animator was not ready for
    val cloth = body.children.flatMap { it.children }.filter { it.name == "Cape" || it.name == "ScarfEnd" }            // hangs on a hinge: turned about its x it lifts backwards
    val seat get() = if (gunner) gunnerSeat else pilotSeat
}
class Later(val at: Float, val crew: Crew, val move: String)
class Crew(val racer: ScriptEntity) {
    var pilot: Kid? = null
    var gunner: Kid? = null
    val kids get() = listOfNotNull(pilot, gunner)
    var turning = listOf<ScriptEntity>()             // the parts that turn with the steering
    var turnAll = true
    var steer = 0f
    var yaw: Float? = null
    var crouch = 0f
    var crouchTo = 0f
    var leapFrom: Vector3f? = null       // on their way onto this GT: where they were, from it (world)
    var leapT = 0f
    // Off the GT: `at` is where they stand, `shown` where they are drawn (it follows smoothly).
    var afoot = false
    val at = Vector3f()
    val shown = Vector3f()
    val turn = Quaternionf()
    var facing = 180f
    var t = 0f
    var pace = 0f
    val last = Vector3f()                // where the GT was, for the wind in cape and scarf
    var wind = 0f                        // m/s, smoothed
    var cheerTo = -1f                    // until when they cheer (`now`)
    var cheerAsked = 0f
}
val crews = ArrayList<Crew>()
val later = ArrayList<Later>()
var now = 0f
var frame = 0
var posing = false                       // the Title and its Garage
val podium = HashSet<String>()
val outs = HashSet<String>()
var regrip = 0                           // GtLooks.kts and Brawl.kts change the sleds on the same events: looked at a frame later

fun crewOf(name: Any?) = crews.firstOrNull { it.racer.name == name }
fun of(m: Any?, key: String) = (m as? Map<*, *>)?.get(key)
fun floats(v: Any?) = (v as? List<*>)?.map { (it as? Number)?.toFloat() ?: 0f } ?: listOf()
fun smooth(v: Float): Float { val k = v.coerceIn(0f, 1f); return k * k * (3f - 2f * k) }

// ---- Who rides, and what they wear -----------------------------------------------------------------------------------------------------

fun option(looks: Map<*, *>?, key: String, size: Int): Int {
    val i = (looks?.get(key) as? Number)?.toInt() ?: defaults.getValue(key)
    return if (i in 0 until size) i else defaults.getValue(key)
}

// The players on an online GT who are here, pilot first; null for an offline GT.
fun players(ctx: ScriptContext, gt: ScriptEntity): List<ScriptNetPlayer>? {
    val i = gt.name.removePrefix("Net_").toIntOrNull()?.takeIf { gt.name.startsWith("Net_") } ?: return null
    val match = ((ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*>)?.getOrNull(i - 1) as? List<*>
    return (match ?: listOf<Any?>()).mapNotNull { ctx.net.player((it as Number).toInt()) }
}

fun number(gt: ScriptEntity) = gt.name.substringAfter('_', "0").toIntOrNull() ?: 0
fun mine(ctx: ScriptContext) = ctx.saves.data["looks"] as? Map<*, *>
fun paint(looks: Map<*, *>?) = option(looks, "paint", colors.size)
fun head(looks: Map<*, *>?) = option(looks, "helmet", colors.size + 1).let { if (it == 0) paint(looks) else it - 1 }

// The looks of the riders of a GT: the pilot's, and the gunner's of a duo.
fun looksOf(ctx: ScriptContext, gt: ScriptEntity): List<Map<*, *>?> {
    players(ctx, gt)?.let { here ->
        val paint = mapOf("paint" to (number(gt) - 1) % colors.size)                          // never opened the Garage
        return here.take(2).map { p -> mapOf("kid" to p.id % kidNames.size) + (p.data["looks"] as? Map<*, *> ?: paint) }.ifEmpty { listOf(paint) }
    }
    val me = mine(ctx)
    val mode = ctx.saves.data["mode"]
    val duo = mode == "doubles" || (mode == "standing" && ctx.saves.data["duo"] == true)
    val second = option(me, "trim", colors.size)                                              // the gunner's hat
    if (gt.name.startsWith("Racer_")) {
        val kid = option(me, "kid", kidNames.size)
        val others = ((if (duo) 2 else 1) until kidNames.size).map { (kid + it) % kidNames.size }
        val hats = rivalHats.filter { it != head(me) && !(duo && it == second) }
        val n = number(gt) - 1
        val first = 5 * mountains.indexOf(ctx.scene.name).coerceAtLeast(0)                    // five rivals a race: the next mountain goes on with the next five
        return listOf(mapOf("kid" to others[(first + n) % others.size], "helmet" to 1 + hats[n % hats.size]))
    }
    // A second player on this computer has no looks of their own: the next kid, in the colour of the runners.
    return if (duo && gt.name == "Player") listOf(me, mapOf("kid" to (option(me, "kid", kidNames.size) + 1) % kidNames.size, "paint" to paint(me), "helmet" to 1 + second)) else listOf(me)
}

fun dress(ctx: ScriptContext, k: Kid, looks: Map<*, *>?, ghost: Boolean) {
    val hat = hatNames[option(looks, "hat", hatNames.size)]
    val parts = k.body.children.map { it.name }
    val glasses = if (ghost || ("Glasses" in parts && !posing)) setOf() else setOf("Glasses", "Lenses")
    val shows = (if (hat == "Own" && "Hat" !in parts) banded else worn[hatNames.indexOf(hat)]).map { if (it == "HairHelmet" && it !in parts) "HairHat" else it } +
        geared[option(looks, "gear", gearNames.size)] + glasses
    val hatColour = colors[head(looks)]
    val coat = colors[paint(looks)]
    for (p in k.body.children) {
        p.active = p.name in shows
        for (e in listOf(p) + p.children) {
            val m = e.getComponent(ScriptMaterial::class) ?: continue
            if (ghost) glow(m) else if (e.name in hatColoured) m.color = hatColour else if (e.name in coatColoured) m.color = coat
        }
    }
    if (ghost) k.body.getComponent(ScriptMaterial::class)?.let { glow(it) }
}
fun glow(m: ScriptMaterial) { m.color = Vector4f(0.75f, 0.88f, 1f, 1f); m.emissive = Vector3f(0.25f, 0.35f, 0.5f) }

// The rider of a seat: the one who sits there when it is the same kid, else a new one.
fun seat(ctx: ScriptContext, c: Crew, had: Kid?, looks: Map<*, *>?, gunner: Boolean): Kid? {
    val kid = option(looks, "kid", kidNames.size)
    val k = if (had?.kid == kid) had else {
        had?.let { ctx.scene.destroy(it.body) }
        val body = ctx.scene.spawn(kidPrefabs[kid][if (gunner) 1 else 0], null, c.racer) ?: return null
        body.name = if (gunner) "Gunner" else "Rider"
        Kid(body, kid, gunner).also { sit(it) }
    }
    dress(ctx, k, looks, c.racer.name == "Ghost")
    return k
}
fun sit(k: Kid) { k.body.transform.position.set(k.seat); k.body.transform.setOrientation(Quaternionf()) }

fun crew(ctx: ScriptContext, c: Crew) {
    val looks = looksOf(ctx, c.racer)
    c.pilot = seat(ctx, c, c.pilot, looks[0], false)
    if (looks.size > 1) c.gunner = seat(ctx, c, c.gunner, looks[1], true)
    else c.gunner = c.gunner?.let { ctx.scene.destroy(it.body); null }
}

// ---- Moves -----------------------------------------------------------------------------------------------------------------------------

// A move that is being played is not asked for again: the controller would keep it for later.
fun ask(k: Kid, move: String) {
    val a = k.anim ?: return
    if (k.gunner && move == "cheer") return               // the pilot's only
    if (a.state == (if (move == "ride") "riding" else if (k.gunner && move.substringBefore('_') in setOf("throw", "kick", "hit")) "copilot_$move" else move)) return
    k.asked = if (a.setTrigger(move)) null else move
}
fun ask(c: Crew, move: String) = c.kids.forEach { ask(it, move) }
// Only a rider who sits throws, kicks and is kicked. In a duo the copilot throws and kicks; a kick at them rocks both, together.
fun act(c: Crew, move: String) { if (!c.afoot) { if (move.startsWith("hit")) ask(c, move) else (c.gunner ?: c.pilot)?.let { ask(it, move) } } }

// Which side of a GT a way (world) goes.
fun side(gt: ScriptEntity, x: Float, z: Float): String {
    val left = Quaternionf(gt.transform.orientation).transform(Vector3f(1f, 0f, 0f))
    return if (left.x * x + left.z * z > 0f) "left" else "right"
}
fun sideOf(gt: ScriptEntity, other: ScriptEntity): String {
    val a = gt.transform.position
    val b = other.transform.position
    return side(gt, b.x - a.x, b.z - a.z)
}

fun kicked(attacker: Crew?, target: Crew?) {
    if (attacker == null || target == null) return
    act(attacker, "kick_${sideOf(attacker.racer, target.racer)}")
    later.add(Later(now + 0.1f, target, "hit_${sideOf(target.racer, attacker.racer)}"))          // the foot is there
}

// Over the line (see the top). Any other move comes first, and the cheer goes on after it.
fun finished(ctx: ScriptContext, c: Crew) { c.cheerTo = now + (ctx.properties["cheerSeconds"]?.toFloatOrNull() ?: 5f) }
fun cheer(c: Crew) {
    val k = c.pilot ?: return
    val name = c.racer.name
    val cheers = name !in outs && !c.afoot && c.leapFrom == null && c.cheerTo >= 0f && (now < c.cheerTo || name in podium)
    if (k.anim?.state != (if (cheers) "riding" else "cheer") || now < c.cheerAsked) return
    c.cheerAsked = now + 0.5f
    if (cheers) ask(k, "cheer") else if (!c.afoot && c.leapFrom == null) ask(k, "ride")
}

// Onto their GT, which is at `p`: a leap from close by, else (back at a gate) at once.
fun leap(c: Crew, from: Vector3f) {
    c.afoot = false
    c.crouch = 0f
    if (from.length() > 9f) { c.leapFrom = null; c.kids.forEach { sit(it); ask(it, "ride") }; return }
    c.leapFrom = from
    c.leapT = 0f
    ask(c, "tackle")                      // it goes on into `land` by itself
}

fun walk(c: Crew, p: List<Float>) {
    if (p.size < 4) return
    if (!c.afoot) {
        c.afoot = true
        c.leapFrom = null
        c.crouch = 0f
        c.t = 0f
        c.pace = 0f
        c.turn.set(c.racer.transform.orientation)
        c.shown.set(pilotSeat.x, 0f, pilotSeat.z).rotate(c.turn).add(p[0], p[1] - 0.3f, p[2])
        ask(c, "fall")
    }
    c.at.set(p[0], p[1], p[2])
    c.facing = p[3]
}

fun drawWalk(c: Crew, dt: Float) {
    c.t += dt
    val before = Vector3f(c.shown)
    c.shown.lerp(c.at, minOf(18f * dt, 1f))
    val moved = if (dt > 0f) before.distance(c.shown) / dt else 0f
    c.pace += (moved - c.pace) * minOf(10f * dt, 1f)
    c.turn.slerp(Quaternionf().rotateY(Math.toRadians(c.facing.toDouble()).toFloat()), minOf(12f * dt, 1f))
    val fly = (c.t / 0.45f).coerceIn(0f, 1f)
    val toLocal = Quaternionf(c.racer.transform.orientation).conjugate()
    for (k in c.kids) {
        val p = Vector3f(c.shown).add(0f, 2.4f * fly * (1f - fly), 0f)
        if (k.gunner) p.add(Vector3f(-0.8f, 0f, -0.5f).rotate(c.turn))                     // beside the pilot, not in them
        k.body.transform.position.set(p.sub(c.racer.transform.position).rotate(toLocal))
        k.body.transform.setOrientation(Quaternionf(toLocal).mul(c.turn))
        k.anim?.setFloat("pace", if (c.t < 1.5f) 0f else c.pace)
    }
}

fun drawLeap(ctx: ScriptContext, c: Crew, from: Vector3f, dt: Float) {
    c.leapT += dt
    val k = (c.leapT / (ctx.properties["leapSeconds"]?.toFloatOrNull() ?: 0.45f)).coerceIn(0f, 1f)
    val way = 1f - smooth(k)             // 1 = where they were, 0 = on the GT
    val off = Vector3f(from.x * way, from.y * way + 4.4f * k * (1f - k), from.z * way).rotate(Quaternionf(c.racer.transform.orientation).conjugate())
    for (r in c.kids) {
        r.body.transform.position.set(Vector3f(r.seat).add(off))
        r.body.transform.setOrientation(Quaternionf())
    }
    if (k >= 1f) c.leapFrom = null
}

// The cape and the scarf's end in the wind of the ride: hanging when they stand still, lifted at speed, with a small wave. The pilot's cape hangs still in front of a copilot, or it would go into them.
fun drawCloth(ctx: ScriptContext, c: Crew, i: Int, dt: Float) {
    if (dt <= 0f) return
    val way = c.last.distance(c.racer.transform.position)                // by physics steps: nothing in one frame, a whole step in the next, which a fast frame would take for a great speed
    val moved = if (way > 3f) c.wind else way / dt                       // further: put somewhere else
    c.last.set(c.racer.transform.position)
    c.wind += ((if (c.afoot) c.pace else moved) - c.wind) * minOf(4f * dt, 1f)
    val k = (c.wind / (ctx.properties["clothSpeed"]?.toFloatOrNull() ?: 25f)).coerceIn(0f, 1f)
    val most = ctx.properties["clothLift"]?.toFloatOrNull() ?: 25f
    for (r in c.kids) for (e in r.cloth) {
        val still = e.name == "Cape" && !r.gunner && c.gunner != null && !c.afoot
        e.transform.rotation.set(if (still) 0f else k * (most + 3.5f * sin(now * 9f + i * 1.7f + (if (e.name == "Cape") 0f else 1f))), 0f, 0f)
    }
}

// ---- The steering ----------------------------------------------------------------------------------------------------------------------

fun turns(e: ScriptEntity) = e.name in setOf("Ski", "Strut", "Steer", "Retro_Bar", "Comet_Grips", "Grips") || e.name.endsWith("_Ski") || e.name.endsWith("_Steer")
fun hold(c: Crew) {
    val parts = c.racer.children
    c.turning = parts.filter { turns(it) }
    c.turnAll = true
    val grips = parts.firstOrNull { it.name == "Grips" }
    val held = grips?.children?.map { steerings.indexOf(it.name) }?.maxOrNull() ?: 0
    c.pilot?.anim?.setFloat("grip", held.coerceAtLeast(0).toFloat())
}

// With what the racer steers; another player's GT online with how it turns.
fun drawSteering(ctx: ScriptContext, c: Crew, dt: Float) {
    if (dt <= 0f) return
    val here = players(ctx, c.racer)
    val to = if (here == null || here.firstOrNull()?.id == ctx.net.localPlayer.id) c.racer.getComponent(ScriptVehicle::class)?.steering ?: 0f else {
        val f = Quaternionf(c.racer.transform.orientation).transform(Vector3f(0f, 0f, 1f))
        val yaw = atan2(f.x, f.z)
        val by = yaw - (c.yaw ?: yaw)
        c.yaw = yaw
        (-atan2(sin(by), cos(by)) / dt / 0.9f).coerceIn(-1f, 1f)
    }
    val next = c.steer + (to - c.steer) * minOf(10f * dt, 1f)
    if (abs(next - c.steer) < 0.0005f && !c.turnAll) return
    c.turnAll = false
    c.steer = next
    val q = Quaternionf().rotateAxis(-0.55f * next, 0f, 0.766f, -0.643f)
    for (p in c.turning) p.transform.setOrientation(q)
}

// The event's amount as the clips have it: a tuck (0.5) bends nearly all the way down, braking (-0.5) leans all the way back.
fun lean(amount: Float) = if (amount > 0f) 0.6f + 0.4f * amount else (2f * amount).coerceAtLeast(-1f)

// ---- The scene -------------------------------------------------------------------------------------------------------------------------

// In the Title, behind its pages. `asked`: somebody waits to leave.
var ahead: ScriptPreload? = null
var asked = false
fun loadAhead(ctx: ScriptContext) {
    ctx.events.on("ahead.ask") { _ -> if (ahead?.ready != false) ctx.events.emit("ahead.loaded", "riders") else asked = true }
    ahead = ctx.scene.preload(kidPrefabs.map { it[0] } + kidPrefabs.map { it[1] }) { done ->
        if (done.failures.isEmpty()) ctx.log.info("Riders: all ${kidNames.size} kids are loaded ahead") else ctx.log.warn("Riders: could not load ahead ${done.failures}")
        if (asked) ctx.events.emit("ahead.loaded", "riders")
    }
}

onCreate { ctx ->
    val sleds = (ctx.saves.data["looks.catalog"] as? Map<*, *>) ?: mapOf<String, Any?>()
    ctx.saves.data["looks.catalog"] = HashMap<Any?, Any?>(sleds).also {
        it.putAll(mapOf("kid" to kidNames, "helmet" to listOf("Match") + colorNames, "hat" to hatNames, "hat.stars" to hatStars, "gear" to gearNames, "gear.stars" to gearStars))
    }
    posing = ctx.scene.find("GarageCanvas") != null
    if (posing) loadAhead(ctx)
    val trial = ctx.saves.data["mode"] == "timetrial" && !ctx.net.isOnline
    val online = ctx.net.isOnline && ctx.scene.find("Net_1") != null
    val names = if (online) ((ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*> ?: listOf<Any?>()).indices.map { "Net_${it + 1}" }
        else listOf("Player") + (if (trial) listOf("Ghost") else (1..9).map { "Racer_$it" })
    for (n in names) ctx.scene.find(n)?.let { crews.add(Crew(it)) }
    for (c in crews) crew(ctx, c)
    ctx.log.info("Riders: " + crews.joinToString { c -> "${c.racer.name} ${c.kids.joinToString("+") { kidNames[it.kid] }}" })

    fun again() { for (c in crews) crew(ctx, c); regrip = 2 }
    for (e in listOf("looks.changed", "net.playerChanged", "net.playerLeft")) ctx.events.on(e) { _ -> again() }
    ctx.events.on("racer.gone") { n -> crews.removeAll { it.racer.name == n } }
    ctx.events.on("gt.crouch") { m -> crewOf(of(m, "racer"))?.crouchTo = lean((of(m, "amount") as? Number)?.toFloat() ?: 0f) }
    ctx.events.on("gt.on_foot") { m -> crewOf(of(m, "racer"))?.let { walk(it, floats(of(m, "at"))) } }
    ctx.events.on("gt.seated") { m ->
        val p = floats(of(m, "at"))
        crewOf(of(m, "racer"))?.let { if (it.afoot && p.size >= 3) leap(it, Vector3f(it.shown).sub(p[0], p[1], p[2])) }
    }
    ctx.events.on("gt.steal") { m ->
        val to = floats(of(m, "to"))
        val from = floats(of(m, "from"))
        val thief = crewOf(of(m, "thief")) ?: return@on
        if (to.size < 9 || from.size < 9) return@on
        val at = floats(of(m, "leap")).takeIf { it.size >= 3 } ?: from
        leap(thief, (if (thief.afoot) Vector3f(thief.shown) else Vector3f(at[0], at[1], at[2])).sub(to[0], to[1], to[2]))
        if (of(m, "take") != true) crewOf(of(m, "target"))?.let { t ->
            val f = Quaternionf().rotationXYZ(0f, Math.toRadians(to[4].toDouble()).toFloat(), 0f).transform(Vector3f(0f, 0f, 1f))
            walk(t, listOf(to[0], to[1] - 0.45f, to[2], Math.toDegrees(atan2(f.x, f.z).toDouble()).toFloat()))
        }
        regrip = 2
    }
    ctx.events.on("gt.stolen") { _ -> regrip = 2 }
    ctx.events.on("gt.kicked") { m -> kicked(crewOf(of(m, "attacker")), crewOf(of(m, "target"))) }
    ctx.events.on("brawl.result") { m -> if (of(m, "kind") == "kick" && of(m, "result") == "miss") crewOf(of(m, "attacker"))?.let { act(it, "kick_right") } }
    ctx.events.on("snowball.windup") { m -> crewOf(of(m, "racer"))?.let { act(it, "throw_${of(m, "side")}") } }
    ctx.events.on("snowball.thrown") { m ->
        val c = crewOf(of(m, "thrower")) ?: return@on
        val b = floats(of(m, "ball"))
        if (b.size == 6 && (of(m, "by") as? Number)?.toInt() != ctx.net.localPlayer.id) {
            val v = c.racer.getComponent(ScriptRigidBody::class)?.linearVelocity ?: Vector3f()
            act(c, "throw_${side(c.racer, b[3] - v.x, b[5] - v.z)}")
        }
    }
    ctx.events.on("race.racer_finished") { n -> crewOf(n)?.let { finished(ctx, it) }; if (outs.isNotEmpty()) podium.add(n.toString()) }          // Last One Standing: the last one is the winner
    ctx.events.on("standing.out") { m -> outs.add(of(m, "racer").toString()) }
    ctx.events.on("race.finished") { m -> (of(m, "podium") as? List<*>)?.let { l -> podium.clear(); podium.addAll(l.map { it.toString() }) } }
    ctx.events.on("avalanche.caught") { n -> crewOf(n)?.let { if (it.afoot && it.t > 1f) { it.t = 0.2f; ask(it, "fall") } } }       // knocked down again
}

onUpdate { ctx, dt ->
    now += dt
    frame++
    if (frame < 4 || (regrip > 0 && --regrip == 0)) crews.forEach { hold(it) }
    later.filter { it.at <= now }.forEach { later.remove(it); act(it.crew, it.move) }
    for ((i, c) in crews.withIndex()) {
        drawCloth(ctx, c, i, dt)
        drawSteering(ctx, c, dt)
        cheer(c)
        if (c.afoot) drawWalk(c, dt) else c.leapFrom?.let { drawLeap(ctx, c, it, dt) }
        c.crouch += ((if (c.afoot) 0f else c.crouchTo) - c.crouch) * minOf(12f * dt, 1f)
        for (k in c.kids) {
            k.anim?.setFloat("steer", -c.steer)
            k.anim?.setFloat("crouch", c.crouch)
            if (k.gunner) k.anim?.setFloat("broad", if (c.pilot?.let { kidNames[it.kid] } in broadKids) 1f else 0f)
            k.asked?.let { ask(k, it) }
        }
    }
}
