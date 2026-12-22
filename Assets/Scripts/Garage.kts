// The Garage: the player's GT on a turntable and one button per look (Paint, Runners, Jacket, Body shape); each press
// picks the next option. Body shapes need stars (medals: bronze 1, silver 2, gold 3 per mountain): a locked shape is
// shown but not kept. Back (Esc, gamepad B) saves the looks in the slot `slot` and goes back to the title screen.
// Looks: ctx.saves.data["looks"] (option indexes), catalogue from GtLooks.kts (ctx.saves.data["looks.catalog"]).
// Events in: ui.clicked. Events out: looks.changed.
// @param slot: String = profile
// @param turnSpeed: Float = 25.0

val stars = mapOf("bronze" to 1, "silver" to 2, "gold" to 3)
val rows = listOf("paint" to "PaintLabel", "trim" to "TrimLabel", "jacket" to "JacketLabel", "shape" to "ShapeLabel")
val defaults = mapOf("paint" to 0, "trim" to 1, "jacket" to 1, "shape" to 0)
var keptShape = 0
var starCount = 0
var shown = false

fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)

fun looks(ctx: ScriptContext): HashMap<String, Any?> {
    val m = ctx.saves.data["looks"] as? Map<*, *>
    val out = HashMap<String, Any?>()
    for ((k, d) in defaults) out[k] = (m?.get(k) as? Number)?.toInt() ?: d
    return out
}

@Suppress("UNCHECKED_CAST")
fun catalog(ctx: ScriptContext, key: String) =
    ((ctx.saves.data["looks.catalog"] as? Map<*, *>)?.get(key) as? List<Any?>) ?: listOf()

fun options(ctx: ScriptContext, row: String) = catalog(ctx, if (row == "shape") "shapes" else "colors")
fun shapeStars(ctx: ScriptContext, i: Int) = (catalog(ctx, "shapeStars").getOrNull(i) as? Number)?.toInt() ?: 0

fun refresh(ctx: ScriptContext) {
    val l = looks(ctx)
    for ((row, label) in rows) {
        val names = options(ctx, row)
        val i = (l[row] as Int)
        val group = if (row == "shape") "shape" else "color"
        text(ctx, label)?.args = listOf(names.getOrNull(i)?.let { "@$group.${it.toString().lowercase()}" } ?: "-")
    }
    val shape = l["shape"] as Int
    val need = shapeStars(ctx, shape)
    text(ctx, "LockText")?.let {
        it.visible = need > starCount
        it.args = listOf(options(ctx, "shape").getOrNull(shape)?.let { "@shape.${it.toString().lowercase()}" } ?: "-", need.toString())
    }
}

fun saveAndLeave(ctx: ScriptContext) {
    val l = looks(ctx)
    if (shapeStars(ctx, l["shape"] as Int) > starCount) l["shape"] = keptShape   // a locked shape is not kept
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
        l[row] = ((l[row] as Int) + 1) % count
        if (row == "shape" && shapeStars(ctx, l[row] as Int) <= starCount) keptShape = l[row] as Int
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
        keptShape = looks(ctx)["shape"] as Int
        refresh(ctx)
    }
    ctx.scene.find("Player")?.let { it.transform.rotation.y += (ctx.properties["turnSpeed"]?.toFloatOrNull() ?: 25f) * dt }
}
