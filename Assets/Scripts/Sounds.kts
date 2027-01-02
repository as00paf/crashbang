// Every sound effect of a scene (CB-17), on the entity `Sounds`; each child is an Audio Source, silent until this script plays it (Tools/sound_scenes.py puts them there).
// - Loops: the player's runners (glide, and rush on top with speed), carving and braking, ice, the wind, the avalanche, and the runners of the nearest rivals (ride).
// - One-shots at a place: landings, snowballs, kicks, tackles, crashes and the kids' shouts. They go along with the racer they belong to.
// - The race's signals and the menus' blips, NES-like, the same volume everywhere.
// Rules: `gap` keeps each from coming more than a few times a second, the player's own apart from
// the rivals'; nothing beyond `far` m from the camera. The player's Effects volume (ctx.game, Title.kts) is the engine's business.
// The engine's own sounds of a sled on snow, ice and wood are silenced in Assets/Data/Surfaces (Tools/sound_scenes.py).
// A paused game plays the menus' blips only: what happens then is not made up for. Loops stop and go on by themselves.
// What the racers do on the snow comes from Snow.kts, so other players' GTs (NetRace.kts) sound too.
// Shouts: kid 1 is the player's, 1 and 2 the rivals' in turn.
// Events in: snow.riders, snow.landed, snowball.windup, snowball.thrown, snowball.burst, snowball.hit, gt.kicked, gt.knock, gt.stolen, gt.knocked_off, gt.reset, gt.flying, avalanche.caught, race.state, race.countdown,
//   race.gate, race.racer_finished, race.hud, race.message, race.finished, results.shown, ui.focus_changed, ui.clicked, title.page, menu.locked.
// Events out: snow.ask, sound.played (Map kind/racer/volume), for the tests.
// @param player: String = Player
// @param far: Float = 60.0
// @param menu: Bool = false

import kotlin.math.exp
import kotlin.math.pow

// How loud, 1 = as the file. The files are all as loud as each other (Tools/sounds.py), so these are the mix.
val loud = mapOf(
    "glide" to 0.7f, "rush" to 0.65f, "carve" to 0.65f, "ice" to 0.5f, "wind" to 0.32f, "avalanche" to 1f, "ride" to 0.7f,
    "land" to 0.7f, "land_big" to 0.9f, "throw" to 0.5f, "burst" to 0.55f, "hit" to 0.95f, "kick" to 0.85f, "tackle" to 0.9f, "crash" to 0.9f,
    "banzai" to 0.8f, "yahoo" to 0.8f, "whoa" to 0.8f, "laugh" to 0.7f, "ouch" to 0.7f,
    "count" to 0.5f, "go" to 0.6f, "gate" to 0.35f, "gate_missed" to 0.45f, "place_up" to 0.35f, "place_down" to 0.3f, "refill" to 0.4f, "warning" to 0.5f,
    "finish" to 0.55f, "medal_gold" to 0.6f, "medal_silver" to 0.6f, "medal_bronze" to 0.6f, "medal_none" to 0.5f,
    "menu_move" to 0.22f, "menu_choose" to 0.35f, "menu_back" to 0.35f, "menu_locked" to 0.4f)
// The least time between two of a kind, s: the player's, and the rivals' among themselves.
val shouts = setOf("banzai", "yahoo", "whoa", "laugh", "ouch")
fun gap(kind: String, mine: Boolean) = when (kind) {
    "banzai" -> if (mine) 6f else 8f
    "laugh", "ouch" -> if (mine) 2.5f else 5f
    "yahoo", "whoa" -> if (mine) 1.5f else 3f
    "place_up", "place_down" -> 1.5f
    "gate", "gate_missed" -> 0.5f
    "menu_move" -> 0.07f
    else -> if (mine) 0.25f else 0.4f
}

class Shot(val entity: ScriptEntity, val source: ScriptAudioSource) { var on: ScriptEntity? = null }
class Loop(val entity: ScriptEntity, val source: ScriptAudioSource) { var level = 0f; var rider: String? = null }
class Later(val kind: String, val racer: String?, val at: Vector3f?, val scale: Float, var t: Float)

val shots = HashMap<String, ArrayList<Shot>>()
val turn = HashMap<String, Int>()
val loops = HashMap<String, Loop>()
val rides = ArrayList<Loop>()
val last = HashMap<String, Float>()        // kind and whose: when it was heard
val later = ArrayList<Later>()
val fell = LinkedHashSet<String>()         // knocked off since the last frame
val struck = HashMap<String, Float>()      // kicked, tackled or swept off: no tree was in the way
val inAir = HashSet<String>()              // has shouted in this flight
val entities = HashMap<String, ScriptEntity?>()
var riders: Map<*, *> = mapOf<String, FloatArray>()     // Snow.kts: speed m/s, carving 0..1, ground (0 air, 1 snow, 2 ice, 3 other), braking 0/1
var now = 0f
var me = "Player"
var camera: ScriptEntity? = null
var avalanche: ScriptEntity? = null
var racingFor = -1f                        // s since GO, < 0 before it and after the finish
var place = 0
var newPlace = 0
var newFor = 0f
var chooseIn = 0f
var page = "Main"
var pageWas = "Main"                       // in the last frame: Title.kts may have gone back before this script looks
var blip: String? = null                   // the menu sound of this frame
var quietFor = 0.5f                        // after a click or a new page the focus moves by itself

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def
fun of(m: Any?, key: String) = (m as? Map<*, *>)?.get(key)
fun racer(ctx: ScriptContext, name: String?) = if (name == null) null else entities.getOrPut(name) { ctx.scene.find(name) }

// This player's GT: online the one of their crew (NetRace.kts).
fun myName(ctx: ScriptContext): String {
    val crews = if (ctx.net.isOnline) (ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*> else null
    val i = crews?.indexOfFirst { c -> (c as List<*>).any { (it as? Number)?.toInt() == ctx.net.localPlayer.id } } ?: -1
    return if (i >= 0) "Net_${i + 1}" else ctx.properties["player"] ?: "Player"
}

// A sound of `racer`, or at a place, or (neither) one without a place.
fun play(ctx: ScriptContext, kind: String, racer: String? = null, at: Vector3f? = null, scale: Float = 1f) {
    val paused = ctx.game.paused
    if (paused && !kind.startsWith("menu_")) return
    val who = racer(ctx, racer)
    val p = at ?: who?.transform?.position
    if (p != null && (camera?.transform?.position?.distance(p) ?: 0f) > prop(ctx, "far", 60f)) return
    val mine = racer == me || (racer == null && at == null)
    val key = if (mine) "$kind mine" else kind
    if (!paused && now - (last[key] ?: -99f) < gap(kind, mine)) return       // `now` stands still in a pause
    val voice = if (kind in shouts) (if (mine) "shout mine" else "shout") else null
    if (voice != null && now - (last[voice] ?: -99f) < 1f) return
    val kid = if (voice == null) "" else if (mine) "_1" else "_${1 + (racer ?: "").hashCode().and(1)}"
    val pool = shots["$kind$kid"] ?: return
    last[key] = now
    if (voice != null) last[voice] = now
    val i = turn[kind] ?: 0
    turn[kind] = i + 1
    val s = pool.firstOrNull { !it.source.isPlaying } ?: pool[i % pool.size]
    if (p != null) s.entity.transform.position.set(p)
    s.on = who.takeIf { at == null }
    val volume = ((loud[kind] ?: 0.5f) * scale).coerceIn(0f, 1f)
    s.source.volume = volume
    s.source.stop()
    s.source.play()
    ctx.events.emit("sound.played", mapOf("kind" to kind, "racer" to racer, "volume" to volume))
}

fun soon(kind: String, racer: String?, t: Float, at: Vector3f? = null, scale: Float = 1f) { later.add(Later(kind, racer, at, scale, t)) }

fun hush(l: Loop, want: Float, dt: Float, fast: Float = 14f) {
    l.level += (want - l.level) * (1f - exp(-fast * dt))
    l.source.volume = l.level.coerceIn(0f, 1f)
}

fun runners(ctx: ScriptContext, dt: Float) {
    val s = riders[me] as? FloatArray
    val speed = s?.get(0) ?: 0f
    val ground = s?.get(2)?.toInt() ?: 0
    val fast = (speed / 26f).coerceIn(0f, 1f)
    val snow = if (ground == 1) 1f else 0f
    val edge = maxOf(s?.get(1) ?: 0f, (s?.get(3) ?: 0f) * 0.7f * minOf(1f, fast * 2f))
    fun set(kind: String, v: Float) { loops[kind]?.let { l ->
        racer(ctx, me)?.let { l.entity.transform.position.set(it.transform.position) }
        hush(l, v * loud.getValue(kind), dt, if (ground == 0) 30f else 14f)
    } }
    set("glide", snow * minOf(1f, fast * 1.8f) * (1f - 0.35f * fast))
    set("rush", snow * fast.pow(1.5f))
    set("carve", snow * edge)
    set("ice", if (ground == 2) (0.35f + 0.65f * edge) * minOf(1f, fast * 2f) else 0f)
    // The wind: by how fast the player goes, more with nothing under the runners.
    loops["wind"]?.let { hush(it, loud.getValue("wind") * (0.12f + 0.88f * fast * fast) * (if (ground == 0 && speed > 3f) 1.25f else 0.9f), dt, 3f) }
}

// The nearest rivals, one source each. A source changes its rider only once it is silent.
fun rivals(ctx: ScriptContext, dt: Float) {
    val eye = camera?.transform?.position ?: return
    chooseIn -= dt
    if (chooseIn <= 0f) {
        chooseIn = 0.3f
        val near = riders.keys.map { it.toString() }.filter { it != me && ((riders[it] as? FloatArray)?.get(0) ?: 0f) > 0.5f }
            .mapNotNull { n -> racer(ctx, n)?.let { n to it.transform.position.distance(eye) } }
            .filter { it.second < prop(ctx, "far", 60f) }.sortedBy { it.second }.take(rides.size).map { it.first }
        for (l in rides) if (l.rider !in near) l.rider = null
        for (n in near) if (rides.none { it.rider == n }) rides.firstOrNull { it.rider == null && it.level < 0.02f }?.rider = n
    }
    for (l in rides) {
        val s = l.rider?.let { riders[it] as? FloatArray }
        racer(ctx, l.rider)?.let { l.entity.transform.position.set(it.transform.position) }
        val fast = ((s?.get(0) ?: 0f) / 26f).coerceIn(0f, 1f)
        val want = if (s == null || s[2] < 1f || s[2] > 2f) 0f else loud.getValue("ride") * fast * (0.7f + 0.3f * s[1]) * if (s[2] == 2f) 0.4f else 1f
        hush(l, want, dt, if (l.rider == null) 20f else 12f)
    }
}

// Won or lost a place: only once it has held for a moment, or two side by side would play a tune.
fun places(ctx: ScriptContext, dt: Float) {
    if (racingFor < 0f) return
    racingFor += dt
    if (newPlace == 0) return
    newFor += dt
    if (newPlace == place || place == 0 || racingFor < 3f) { if (racingFor < 3f || place == 0) place = newPlace; newFor = 0f; return }
    if (newFor < 0.5f) return
    play(ctx, if (newPlace < place) "place_up" else "place_down")
    place = newPlace
}

onCreate { ctx ->
    me = myName(ctx)
    camera = ctx.scene.find("Camera")
    avalanche = ctx.scene.find("Avalanche")
    for (c in ctx.entity.children) {
        val s = c.getComponent(ScriptAudioSource::class) ?: continue
        val kind = c.name.substringBefore('.')                       // burst.1, burst.2: two of a kind may be heard at once
        if (!s.loops) { shots.getOrPut(kind) { ArrayList() }.add(Shot(c, s)); continue }
        val l = Loop(c, s)
        if (kind == "ride") rides.add(l) else loops[kind] = l
        s.volume = 0f
        s.play()
    }
    ctx.log.info("Sounds: ${shots.values.sumOf { it.size }} one-shots, ${loops.size + rides.size} loops")

    ctx.events.on("snow.riders") { m -> (m as? Map<*, *>)?.let { riders = it } }
    ctx.events.emit("snow.ask", null)
    ctx.events.on("snow.landed") { m ->
        val air = (of(m, "air") as? Number)?.toFloat() ?: 0f
        val who = of(m, "racer").toString()
        inAir.remove(who)
        play(ctx, if (air >= 0.8f) "land_big" else "land", who, null, 0.45f + 0.6f * minOf(air, 1f))
    }
    ctx.events.on("gt.flying") { m ->
        val who = of(m, "racer").toString()
        if (((of(m, "air") as? Number)?.toFloat() ?: 0f) > 0.7f && inAir.add(who)) play(ctx, "banzai", who)
    }
    ctx.events.on("snowball.windup") { m -> soon("throw", of(m, "racer")?.toString(), 0.14f) }
    ctx.events.on("snowball.thrown") { m -> if ((of(m, "by") as? Number)?.toInt() != ctx.net.localPlayer.id) play(ctx, "throw", of(m, "thrower")?.toString()) }
    ctx.events.on("snowball.burst") { m ->
        fun c(k: String) = (of(m, k) as? Number)?.toFloat() ?: 0f
        play(ctx, if (of(m, "racer") == true) "hit" else "burst", null, Vector3f(c("x"), c("y"), c("z")))
    }
    ctx.events.on("snowball.hit") { m ->
        val target = of(m, "target").toString()
        play(ctx, "ouch", target)
        of(m, "thrower")?.toString()?.takeIf { it == me || target == me }?.let { soon("laugh", it, 0.45f) }
    }
    ctx.events.on("gt.kicked") { m -> of(m, "target").toString().let { struck[it] = now; play(ctx, "kick", it); soon("ouch", it, 0.08f) } }
    ctx.events.on("gt.knock") { m -> of(m, "target").toString().let { struck[it] = now; play(ctx, "tackle", it) } }
    ctx.events.on("gt.stolen") { m ->
        of(m, "target").toString().let { struck[it] = now; play(ctx, "tackle", it) }
        soon("yahoo", of(m, "thief").toString(), 0.15f)
    }
    ctx.events.on("avalanche.caught") { n -> struck[n.toString()] = now }
    ctx.events.on("gt.knocked_off") { n -> fell.add(n.toString()) }
    ctx.events.on("gt.reset") { n -> fell.remove(n.toString()); inAir.remove(n.toString()) }        // off the run: nobody hit anything

    ctx.events.on("race.state") { s -> if (s == "racing") { racingFor = 0f; place = 0; newPlace = 0 } }
    ctx.events.on("race.countdown") { n -> play(ctx, if ((n as? Number)?.toInt() == 0) "go" else "count") }
    ctx.events.on("race.gate") { m -> if (of(m, "racer") == me) play(ctx, if (of(m, "missed") == true) "gate_missed" else "gate") }
    ctx.events.on("race.racer_finished") { n -> if (n == me) { racingFor = -1f; if (ctx.saves.data["mode"] != "standing") play(ctx, "finish") } }
    ctx.events.on("race.hud") { m -> if (of(m, "left") == null) (of(m, "position") as? Number)?.toInt()?.let { if (it != newPlace) { newPlace = it; newFor = 0f } } }
    ctx.events.on("race.message") { m ->
        when (of(m, "key") ?: m) { "hud.refill" -> play(ctx, "refill"); "hud.avalanche" -> play(ctx, "warning"); "tut.nice" -> play(ctx, "gate") }
    }
    // Last One Standing: how it ended, at once. A race: the medal, with the results.
    ctx.events.on("race.finished") { m -> of(m, "outcome")?.let { play(ctx, if (it == "winner") "medal_gold" else "medal_none") } }
    ctx.events.on("results.shown") { r ->
        quietFor = 0.2f
        if (of(r, "outcome") == null) play(ctx, "medal_${(of(r, "medal") ?: "none").toString().takeIf { "medal_$it" in loud } ?: "none"}")
    }

    // Paused, no onUpdate plays the blip: at once then. The menu that opens takes the focus from nothing: no blip.
    ctx.events.on("ui.focus_changed") { e ->
        val move = e as? ScriptUiFocusChange
        if (move?.to == null) return@on
        if (ctx.game.paused) { if (move.from != null) play(ctx, "menu_move") } else if (blip == null) blip = "menu_move"
    }
    ctx.events.on("ui.clicked") { c ->
        val n = (c as ScriptUiClick).entity.name
        val kind = if (listOf("Back", "Leave", "Quit").any { it in n } || n == "Resume") "menu_back" else "menu_choose"
        if (ctx.game.paused) play(ctx, kind) else if (blip != "menu_locked") blip = kind
    }
    ctx.events.on("menu.locked") { _ -> blip = "menu_locked" }
    ctx.events.on("title.page") { m -> page = of(m, "page").toString(); quietFor = 0.2f }
}

onUpdate { ctx, dt ->
    now += dt
    for (l in later.toList()) { l.t -= dt; if (l.t <= 0f) { later.remove(l); play(ctx, l.kind, l.racer, l.at, l.scale) } }
    for (n in fell) {
        if (now - (struck[n] ?: -99f) > 0.5f) play(ctx, "crash", n)
        soon("whoa", n, 0.1f)
    }
    fell.clear()
    for (pool in shots.values) for (s in pool) s.on?.let { if (s.source.isPlaying) s.entity.transform.position.set(it.transform.position) else s.on = null }
    if (riders.isNotEmpty()) { runners(ctx, dt); rivals(ctx, dt) }
    loops["avalanche"]?.let { l ->
        avalanche?.let { l.entity.transform.position.set(it.transform.position) }
        hush(l, if (avalanche?.visible == true) loud.getValue("avalanche") else 0f, dt, 1.5f)
    }
    places(ctx, dt)
    // Esc or gamepad B on the title's pages is no click.
    if (ctx.properties["menu"] == "true" && pageWas != "Main" && ctx.input.wasActionPressed("ui.cancel") && !ctx.controls.listening && blip != "menu_locked") blip = "menu_back"
    pageWas = page
    quietFor -= minOf(dt, 0.05f)               // the first frame after loading is a long one
    blip?.let { if (it != "menu_move" || quietFor <= 0f) play(ctx, it); if (it != "menu_move") quietFor = 0.2f }
    blip = null
}
