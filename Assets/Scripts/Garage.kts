// The Garage: the player's GT on a turntable and one button per look (the GT: Paint, Runners, Body shape; the rider:
// Jacket, Helmet colour, Hat, Gear); each press picks the next option. Some shapes, hats and gear need stars (medals:
// bronze 1, silver 2, gold 3 per mountain): a locked one is shown but not kept. Back (Esc, gamepad B) saves the looks in the slot `slot` and goes back to the title screen.
// Body shape is a whole sled: it sets the five slots (steering, seat, nose, skis, frame) of the sled as well (CB-15).
// Looks: ctx.saves.data["looks"] (option indexes), catalogue from GtLooks.kts (ctx.saves.data["looks.catalog"]).
// Events in: ui.clicked. Events out: looks.changed.
// @param slot: String = profile
// @param turnSpeed: Float = 25.0

val stars = mapOf("bronze" to 1, "silver" to 2, "gold" to 3)
val rows = listOf("paint" to "PaintLabel", "trim" to "TrimLabel", "shape" to "ShapeLabel", "jacket" to "JacketLabel",
    "helmet" to "HelmetLabel", "hat" to "HatLabel", "gear" to "GearLabel")
val defaults = mapOf("paint" to 0, "trim" to 1, "jacket" to 1, "shape" to 0, "helmet" to 0, "hat" to 0, "gear" to 0)
val slots = listOf("steering", "seat", "nose", "skis", "frame")                  // GtLooks.kts
val groups = mapOf("shape" to "shape", "hat" to "hat", "gear" to "gear")       // their names' string keys; else color
val kept = HashMap<String, Int>()                                             // row -> the last option not locked
var starCount = 0
var shown = false

fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)

fun looks(ctx: ScriptContext): HashMap<String, Any?> {
    val m = ctx.saves.data["looks"] as? Map<*, *>
    val out = HashMap<String, Any?>()
    for ((k, d) in defaults) out[k] = (m?.get(k) as? Number)?.toInt() ?: d
    for (k in slots) out[k] = (m?.get(k) as? Number)?.toInt() ?: out["shape"]
    return out
}

fun pick(l: HashMap<String, Any?>, row: String, i: Int) {
    l[row] = i
    if (row == "shape") for (k in slots) l[k] = i
}

@Suppress("UNCHECKED_CAST")
fun catalog(ctx: ScriptContext, key: String) =
    ((ctx.saves.data["looks.catalog"] as? Map<*, *>)?.get(key) as? List<Any?>) ?: listOf()

fun options(ctx: ScriptContext, row: String) = catalog(ctx, row)
fun starsFor(ctx: ScriptContext, row: String, i: Int) = (catalog(ctx, "$row.stars").getOrNull(i) as? Number)?.toInt() ?: 0
fun nameOf(ctx: ScriptContext, row: String, i: Int) =
    options(ctx, row).getOrNull(i)?.let { "@${groups[row] ?: "color"}.${it.toString().lowercase()}" } ?: "-"

fun refresh(ctx: ScriptContext) {
    val l = looks(ctx)
    for ((row, label) in rows) text(ctx, label)?.args = listOf(nameOf(ctx, row, l[row] as Int))
    val locked = rows.map { it.first }.firstOrNull { starsFor(ctx, it, l[it] as Int) > starCount }
    text(ctx, "LockText")?.let {
        it.visible = locked != null
        if (locked != null) it.args = listOf(nameOf(ctx, locked, l[locked] as Int), starsFor(ctx, locked, l[locked] as Int).toString())
    }
}

fun saveAndLeave(ctx: ScriptContext) {
    val l = looks(ctx)
    for ((row, _) in rows) if (starsFor(ctx, row, l[row] as Int) > starCount) pick(l, row, kept[row] ?: 0)     // locked: not kept
    ctx.saves.data["looks"] = l
    val slot = ctx.properties["slot"] ?: "profile"
    if (!ctx.saves.save(slot)) ctx.log.warn("Garage: could not write the save slot $slot")
    ctx.log.info("Garage: looks saved $l")
    ctx.scene.load("Title")
}

onCreate { ctx ->
    starCount = (ctx.saves.data["progress"] as? Map<*, *>)?.values?.sumOf {
        stars[(it as? Map<*, *>)?.get("medal")?.toString()] ?: 0
    } ?: 0
    text(ctx, "StarsText")?.args = listOf(starCount.toString())
    ctx.events.on("ui.clicked") { click ->
        val name = (click as ScriptUiClick).entity.name
        if (name == "BackButton") { saveAndLeave(ctx); return@on }
        val row = rows.firstOrNull { it.second == name.removeSuffix("Button") + "Label" }?.first ?: return@on
        val l = looks(ctx)
        val count = options(ctx, row).size
        if (count == 0) return@on
        pick(l, row, ((l[row] as Int) + 1) % count)
        if (starsFor(ctx, row, l[row] as Int) <= starCount) kept[row] = l[row] as Int
        ctx.saves.data["looks"] = l
        ctx.events.emit("looks.changed", row)
        refresh(ctx)
    }
}

onUpdate { ctx, dt ->
    if (ctx.input.wasActionPressed("ui.cancel")) { saveAndLeave(ctx); return@onUpdate }
    // The catalogue comes from GtLooks.kts (on the GT), whose onCreate may run after this one.
    if (!shown && ctx.saves.data["looks.catalog"] != null) {
        shown = true
        for ((row, i) in looks(ctx)) kept[row] = i as Int
        refresh(ctx)
    }
    ctx.scene.find("Player")?.let { it.transform.rotation.y += (ctx.properties["turnSpeed"]?.toFloatOrNull() ?: 25f) * dt }
}
