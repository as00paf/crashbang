// Options > Controls (CB-18): the player changes the game's keys and gamepad buttons with ctx.controls, which applies a change
// at once and keeps it for the next run. On `ControlsPanel` (Tools/ui.py controls_page), page "Controls" of Title.kts.
// - One button per binding, Bind_<row>_<column>: columns 1 and 2 are the keyboard (and mouse), 3 and 4 the gamepad. A press
//   on it waits for the next key or button; Escape, Start or 8 seconds leave it as it was.
// - An input another action has: the two change places, and ControlsMessage says so. It is refused when they cannot (below).
// - On foot, cb.run has no row: its keys are those of tuck and brake and always change with them. Its gamepad stick (left,
//   up and down) stays: only tuck (up) and brake (down) may have it too.
// - Steering takes a whole stick on the gamepad: one button for left and right, only a stick moved sideways will do.
// ctx.controls.conflicts is not used: it also names the engine's own actions (moveY, camera.cycle...), which this game
// never reads, cb.run, and not the other direction of the same action.
// Events in: title.page, ui.clicked, controls.press (String code: a press made by a test, only with `test`).
// Events out: controls.listening (Map row/column), controls.answer (Map message/args), after each press.
// @param test: Boolean = false

val rows = listOf("steer_left", "steer_right", "tuck", "brake", "jump", "throw", "kick", "tackle", "reset")
val seconds = 8f

// slot: place in the action's bindings. run: place in cb.run's bindings that follows this one, or -1.
class Cell(val row: String, val column: Int, val action: String, val slot: Int, val run: Int) {
    val button = "Bind_${row}_$column"
    val pad = column > 2
    val stick = pad && action == "cb.steer"
}
val cells = ArrayList<Cell>()
var waiting: Cell? = null
var turn = 0                // drops the answer of a wait that was given up

fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)
fun binding(ctx: ScriptContext, c: Cell) = ctx.controls.action(c.action)!!.bindings[c.slot]
fun title(c: Cell) = if (c.stick) "@controls.name.steer" else "@controls.name.${c.row}"      // short, for the messages
fun isStick(code: String) = code.startsWith("axis.left_") || code.startsWith("axis.right_")
fun stick(code: String) = code.substringBeforeLast('.')             // axis.left_x.neg -> axis.left_x

fun name(c: Cell, code: String, name: String) = when {
    !c.stick -> name                                                // the engine's name, in the player's language
    stick(code) == "axis.right_x" -> "@controls.right_stick"
    else -> "@controls.left_stick"
}

fun say(ctx: ScriptContext, key: String, vararg args: String) {
    text(ctx, "ControlsMessage")?.let { it.key = "controls.$key"; it.args = args.toList(); it.visible = true }
}

fun answer(ctx: ScriptContext, key: String, vararg args: String) {
    say(ctx, key, *args)
    ctx.log.info("Controls: $key ${args.toList()}")
    ctx.events.emit("controls.answer", mapOf("message" to key, "args" to args.toList()))
}

fun label(ctx: ScriptContext, c: Cell) {
    ctx.scene.find(c.button)?.getComponent(ScriptUiButton::class)?.let {
        val b = binding(ctx, c)
        it.labelKey = if (waiting === c) "controls.waiting" else "controls.binding"
        it.labelArgs = if (waiting === c) listOf() else listOf(name(c, b.code, b.name))
    }
}

// Whether the cell may have this input at all.
fun fits(c: Cell, code: String) = when {
    c.stick -> isStick(code) && stick(code).endsWith("_x")
    stick(code) == "axis.left_y" -> (c.row == "tuck" && code.endsWith(".neg")) || (c.row == "brake" && code.endsWith(".pos"))
    else -> true
}

fun set(ctx: ScriptContext, c: Cell, code: String): Boolean {
    val ok = ctx.controls.rebind(c.action, code, "share", c.slot)
    if (ok && c.run >= 0) ctx.controls.rebind("cb.run", code, "share", c.run)
    return ok
}

fun pressed(ctx: ScriptContext, c: Cell, code: String, pressedName: String) {
    val old = binding(ctx, c)
    val says = name(c, code, pressedName)
    val same = if (c.stick) isStick(code) && stick(code) == stick(old.code) else code == old.code
    if (same) { answer(ctx, "same", says, title(c)); return }
    if (code == "key.f11") { answer(ctx, "reserved", says); return }       // the engine's fullscreen key
    if (!fits(c, code)) { if (c.stick) answer(ctx, "need_stick") else answer(ctx, "running", says); return }
    val holders = cells.filter { h ->
        val has = binding(ctx, h).code
        h !== c && (code == has || ((c.stick || h.stick) && isStick(code) && isStick(has) && stick(code) == stick(has)))
    }
    val other = holders.firstOrNull()
    when {
        other == null ->
            if (set(ctx, c, code)) answer(ctx, "done", title(c), says) else answer(ctx, "refused", says)
        other.row == c.row -> answer(ctx, "same", says, title(c))
        holders.size > 1 || c.stick || !fits(other, old.code) -> answer(ctx, "used", says, title(other))
        // Through a spare key: an action never holds one input twice (steer left and right; tuck and brake in cb.run), the
        // engine drops the second one and the slots after it move up.
        set(ctx, other, "key.f24") && set(ctx, c, code) && set(ctx, other, old.code) -> answer(ctx, "swapped", says, title(other), name(other, old.code, old.name))
        else -> answer(ctx, "refused", says)
    }
}

// The wait is over: what was pressed, or null.
fun finish(ctx: ScriptContext, code: String?, name: String) {
    val c = waiting ?: return
    waiting = null
    turn++
    if (code == null) answer(ctx, "cancelled", title(c)) else pressed(ctx, c, code, name)
    for (x in cells) label(ctx, x)
}

fun wait(ctx: ScriptContext, c: Cell) {
    val mine = ++turn
    waiting = c
    label(ctx, c)
    say(ctx, if (c.stick) "press_stick" else if (c.pad) "press_button" else "press_key", title(c))
    ctx.events.emit("controls.listening", mapOf("row" to c.row, "column" to c.column))
    ctx.controls.listen(if (c.pad) "gamepad" else "keyboard", seconds) { p ->
        if (mine == turn) finish(ctx, p?.code, p?.name ?: "")
    }
}

onCreate { ctx ->
    for (row in rows) {
        val action = if (row.startsWith("steer")) "cb.steer" else "cb.$row"
        val all = ctx.controls.action(action)?.bindings ?: listOf()
        val sign = if (row == "steer_left") -1 else 1
        val keys = all.indices.filter { all[it].device != "gamepad" && (action != "cb.steer" || all[it].scale * sign > 0f) }
        val pads = all.indices.filter { all[it].device == "gamepad" }
        val runs = ctx.controls.action("cb.run")?.bindings ?: listOf()
        val runSign = when (row) { "tuck" -> 1; "brake" -> -1; else -> 0 }
        val run = runs.indices.filter { runs[it].device != "gamepad" && runs[it].scale * runSign > 0f }
        for ((i, slot) in keys.take(2).withIndex()) cells.add(Cell(row, i + 1, action, slot, run.getOrNull(i) ?: -1))
        if (row != "steer_right") for ((i, slot) in pads.take(2).withIndex()) cells.add(Cell(row, i + 3, action, slot, -1))
    }
    for (c in cells) if (ctx.scene.find(c.button) == null) ctx.log.error("Controls: no button ${c.button}")
    for (c in cells) label(ctx, c)
    ctx.events.on("title.page") { m ->
        if ((m as? Map<*, *>)?.get("page") == "Controls") {
            for (c in cells) label(ctx, c)                  // the language may have changed
            text(ctx, "ControlsMessage")?.visible = false
        } else if (waiting != null) {
            turn++
            waiting = null
            ctx.controls.cancel()
        }
    }
    ctx.events.on("controls.press") { code ->
        if (ctx.properties["test"] == "true" && waiting != null) {
            turn++
            ctx.controls.cancel()
            finish(ctx, code.toString(), code.toString())
        }
    }
    ctx.events.on("ui.clicked") { click ->
        val button = (click as ScriptUiClick).entity.name
        if (button == "ControlsResetButton") {
            for (action in cells.map { it.action }.distinct() + "cb.run") ctx.controls.reset(action)
            for (c in cells) label(ctx, c)
            answer(ctx, "reset_done")
        } else cells.firstOrNull { it.button == button }?.let { wait(ctx, it) }
    }
}
