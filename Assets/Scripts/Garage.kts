// The Garage: the player's GT on a turntable and one button per look (the GT: Paint, Runners, Sled; the rider:
// Jacket, Helmet colour, Hat, Gear); each press picks the next option. Sled is a whole sled: it sets its five parts.
// "Mix the parts" opens the Parts page (CB-35) in the same place: Steering, Seat, Nose, Skis and Frame, each from any sled. There the turntable stops, the rider
// steps off, and the sled and the camera turn to the part of the highlighted row (`views`).
// Some sleds, hats and gear need stars (medals: bronze 1, silver 2, gold 3 per mountain), a part those of its sled: a locked one is shown but not kept.
// Back (Esc, gamepad B) leaves the Parts page, or saves the looks in the slot `slot` and goes to the scene `backScene`.
// Looks: ctx.saves.data["looks"] (option indexes; of a slot: which sled's part), catalogue from GtLooks.kts (ctx.saves.data["looks.catalog"]).
// Events in: ui.clicked, ui.focus_changed. Events out: looks.changed.
// @param slot: String = profile
// @param backScene: String = Title
// @param turnSpeed: Float = 25.0

import kotlin.math.exp

val stars = mapOf("bronze" to 1, "silver" to 2, "gold" to 3)
val slots = listOf("steering", "seat", "nose", "skis", "frame")                  // GtLooks.kts
val defaults = mapOf("paint" to 0, "trim" to 1, "jacket" to 1, "shape" to 0, "helmet" to 0, "hat" to 0, "gear" to 0)
val rows = defaults.keys + slots                                             // row paint: PaintButton, PaintLabel
val groups = slots.associateWith { "shape" } + listOf("shape", "hat", "gear").associateWith { it }       // their names' string keys; else color
val kept = HashMap<String, Any?>()                                            // the looks to save: the last options that were not locked
var starCount = 0
var shown = false
var parts = false                                                           // the Parts page is open
var slot = "steering"                                                       // its highlighted row
var last = ""                                                               // the row pressed last

// How each part is looked at: the sled's turn (0: its nose to the camera), the camera's distance and how steeply it looks down (degrees).
class View(val yaw: Float, val far: Float, val down: Float)
val views = mapOf("steering" to View(28f, 2.9f, 30f), "seat" to View(142f, 3.6f, 30f), "nose" to View(22f, 3.2f, 24f), "skis" to View(52f, 3.7f, 24f), "frame" to View(112f, 3.9f, 14f))
val eye = Vector3f()
val tilt = Vector3f()

fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)
fun ui(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiElement::class)
fun label(row: String) = row.replaceFirstChar { it.uppercase() } + "Label"

@Suppress("UNCHECKED_CAST")
fun catalog(ctx: ScriptContext, key: String) =
    ((ctx.saves.data["looks.catalog"] as? Map<*, *>)?.get(key) as? List<Any?>) ?: listOf()

// The option of `row` that shows the same as `i`: some sleds share a part.
fun same(ctx: ScriptContext, row: String, i: Int) = (catalog(ctx, "$row.as").getOrNull(i) as? Number)?.toInt() ?: i
fun starsFor(ctx: ScriptContext, row: String, i: Int) = (catalog(ctx, "$row.stars").getOrNull(i) as? Number)?.toInt() ?: 0
fun nameOf(ctx: ScriptContext, row: String, i: Int) =
    catalog(ctx, row).getOrNull(i)?.let { "@${groups[row] ?: "color"}.${it.toString().lowercase()}" } ?: "-"

fun looks(ctx: ScriptContext): HashMap<String, Any?> {
    val m = ctx.saves.data["looks"] as? Map<*, *>
    val out = HashMap<String, Any?>()
    for ((k, d) in defaults) out[k] = (m?.get(k) as? Number)?.toInt() ?: d
    for (k in slots) out[k] = same(ctx, k, (m?.get(k) as? Number)?.toInt() ?: out["shape"] as Int)
    return out
}

// The sled these parts are, or -1 for a mix.
fun sled(ctx: ScriptContext, l: Map<String, Any?>) = catalog(ctx, "shape").indices.firstOrNull { i -> slots.all { l[it] == same(ctx, it, i) } } ?: -1

// The next option of a row (not one that shows the same as an earlier one).
fun next(ctx: ScriptContext, l: Map<String, Any?>, row: String): Int {
    val count = catalog(ctx, row).size
    val from = if (row == "shape") sled(ctx, l).takeIf { it >= 0 } ?: l[row] as Int else l[row] as Int
    return (1..count).map { (from + it) % count }.first { same(ctx, row, it) == it }
}

fun pick(ctx: ScriptContext, l: HashMap<String, Any?>, row: String, i: Int) {
    val changed = if (row == "shape") slots.associateWith { same(ctx, it, i) } + (row to i) else mapOf(row to i)
    l.putAll(changed)
    if (starsFor(ctx, row, i) <= starCount) kept.putAll(changed)
}

fun refresh(ctx: ScriptContext) {
    val l = looks(ctx)
    for (row in rows) text(ctx, label(row))?.args = listOf(nameOf(ctx, row, l[row] as Int))
    sled(ctx, l).let { text(ctx, label("shape"))?.args = listOf(if (it < 0) "@shape.mixed" else nameOf(ctx, "shape", it)) }
    // A locked sled is one with locked parts. The row pressed last first, else the dearest.
    val locked = (rows - "shape").filter { starsFor(ctx, it, l[it] as Int) > starCount }
        .maxByOrNull { if (it == last) 1000 else starsFor(ctx, it, l[it] as Int) }
    text(ctx, "LockText")?.let {
        it.visible = locked != null
        if (locked != null) it.args = listOf(nameOf(ctx, locked, l[locked] as Int), starsFor(ctx, locked, l[locked] as Int).toString())
    }
}

fun saveAndLeave(ctx: ScriptContext) {
    ctx.saves.data["looks"] = HashMap(if (shown) kept else looks(ctx))
    val slot = ctx.properties["slot"] ?: "profile"
    if (!ctx.saves.save(slot)) ctx.log.warn("Garage: could not write the save slot $slot")
    ctx.log.info("Garage: looks saved ${ctx.saves.data["looks"]}")
    ctx.scene.load(ctx.properties["backScene"] ?: "Title")
}

val rider = Regex("(Rider|Helmet|Gunner|GunnerHelmet|(Beanie|Viking|Crown|Scarf|Pack|Cape)_.*)")
fun page(ctx: ScriptContext, open: Boolean) {
    parts = open
    ui(ctx, "LooksPanel")?.visible = !open
    ui(ctx, "PartsPanel")?.visible = open
    ctx.scene.find("Player")?.children?.forEach { if (rider.matches(it.name)) it.visible = !open }
    if (open) slot = "steering"
    ui(ctx, if (open) "SteeringButton" else "PartsButton")?.focus()
}

fun back(ctx: ScriptContext) = if (parts) page(ctx, false) else saveAndLeave(ctx)

onCreate { ctx ->
    starCount = (ctx.saves.data["progress"] as? Map<*, *>)?.values?.sumOf {
        stars[(it as? Map<*, *>)?.get("medal")?.toString()] ?: 0
    } ?: 0
    text(ctx, "StarsText")?.args = listOf(starCount.toString())
    ctx.scene.find("Camera")?.transform?.let { eye.set(it.position); tilt.set(it.rotation) }
    ctx.events.on("ui.focus_changed") { e ->
        val to = (e as ScriptUiFocusChange).to?.name?.removeSuffix("Button")?.lowercase()
        if (to in slots) slot = to!!
    }
    ctx.events.on("ui.clicked") { click ->
        val name = (click as ScriptUiClick).entity.name
        if (name == "BackButton") { back(ctx); return@on }
        if (name == "PartsButton") { page(ctx, true); return@on }
        val row = name.removeSuffix("Button").lowercase().takeIf { it in rows && shown } ?: return@on
        val l = looks(ctx)
        pick(ctx, l, row, next(ctx, l, row))
        last = row
        ctx.saves.data["looks"] = l
        ctx.events.emit("looks.changed", row)
        refresh(ctx)
    }
}

// Beside the panel, whatever the distance: the sled stands as far right of the middle as in the wide view.
fun look(ctx: ScriptContext, gt: ScriptEntity, dt: Float) {
    val cam = ctx.scene.find("Camera")?.transform ?: return
    val ease = 1f - exp(-7f * dt)
    val v = views.getValue(slot)
    val at = Vector3f(eye)
    val turn = Vector3f(tilt)
    if (parts) {
        val p = gt.transform.position
        val a = Math.toRadians(v.down.toDouble())
        at.set(p.x + (eye.x - p.x) / eye.z * v.far, p.y - 0.15f + v.far * Math.sin(a).toFloat(), p.z + v.far * Math.cos(a).toFloat())
        turn.x = v.down
        val by = ((v.yaw - gt.transform.rotation.y) % 360f + 540f) % 360f - 180f          // the short way round
        gt.transform.rotation.y += by * ease
    }
    cam.position.lerp(at, ease)
    cam.rotation.lerp(turn, ease)
}

onUpdate { ctx, dt ->
    if (ctx.input.wasActionPressed("ui.cancel")) { val leave = !parts; back(ctx); if (leave) return@onUpdate }
    // The catalogue comes from GtLooks.kts (on the GT), whose onCreate may run after this one.
    if (!shown && ctx.saves.data["looks.catalog"] != null) {
        shown = true
        kept.putAll(looks(ctx))
        refresh(ctx)
    }
    val gt = ctx.scene.find("Player") ?: return@onUpdate
    if (!parts) gt.transform.rotation.y += (ctx.properties["turnSpeed"]?.toFloatOrNull() ?: 25f) * dt
    look(ctx, gt, dt)
}
