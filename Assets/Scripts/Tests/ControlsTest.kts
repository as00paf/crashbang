// TEST Controls (Test_Board: a copy of Title, its Controls page with `test`): the page of Controls.kts. The timeline
// menu-controls.jsonl walks to a button and presses it; a timeline presses actions, never keys, so this script then says which
// key or button is pressed (controls.press). Checked after each: the message, the bindings of the actions, the button's label.
// The real keys, and a restart, are Tools/rebind_test.sh. Ends on the project's bindings (they last for the whole `skate test`).

// button, press, message (and the action it names, when it refuses a taken input), then what the actions are bound to
class Step(val button: String, val code: String, val message: String, vararg val bound: Pair<String, String>)
val steps = listOf(
    Step("jump 1", "key.t", "done", "cb.jump" to "key.t pad.a"),
    Step("jump 1", "key.w", "used tuck", "cb.jump" to "key.t pad.a", "cb.tuck" to "key.w key.up axis.rt",
        "cb.run" to "key.w key.s key.up key.down axis.left_y.neg"),
    Step("throw 1", "key.f11", "reserved", "cb.throw" to "key.j mouse.left pad.x pad.rb"),
    Step("throw 1", "mouse.left", "same", "cb.throw" to "key.j mouse.left pad.x pad.rb"),
    Step("throw 3", "axis.left_y.neg", "running", "cb.throw" to "key.j mouse.left pad.x pad.rb"),
    Step("throw 3", "pad.b", "used kick", "cb.throw" to "key.j mouse.left pad.x pad.rb", "cb.kick" to "key.k pad.b"),
    Step("throw 3", "axis.left_x.neg", "used steer", "cb.throw" to "key.j mouse.left pad.x pad.rb",
        "cb.steer" to "key.d key.a key.right key.left axis.left_x.pos"),
    Step("steer_left 3", "pad.a", "need_stick", "cb.jump" to "key.t pad.a"),
    Step("steer_left 3", "axis.right_x.neg", "done", "cb.steer" to "key.d key.a key.right key.left axis.right_x.pos"),
    Step("steer_left 2", "key.right", "used steer_right", "cb.steer" to "key.d key.a key.right key.left axis.right_x.pos"),
    Step("tuck 2", "key.s", "used brake", "cb.tuck" to "key.w key.up axis.rt", "cb.brake" to "key.s key.down axis.lt",
        "cb.run" to "key.w key.s key.up key.down axis.left_y.neg"),
    // The way to exchange W and T: a free key for tuck first.
    Step("tuck 1", "key.g", "done", "cb.tuck" to "key.g key.up axis.rt", "cb.run" to "key.g key.s key.up key.down axis.left_y.neg"),
    Step("jump 1", "key.w", "done", "cb.jump" to "key.w pad.a", "cb.tuck" to "key.g key.up axis.rt"),
    Step("tuck 1", "key.t", "done", "cb.jump" to "key.w pad.a", "cb.tuck" to "key.t key.up axis.rt",
        "cb.run" to "key.t key.s key.up key.down axis.left_y.neg"),                             // run goes with tuck
    // CB-20: looking back has a key others are refused, and is refused theirs.
    Step("jump 1", "key.q", "used look_back", "cb.jump" to "key.w pad.a", "cb.look_back" to "key.q pad.rs"),
    Step("look_back 1", "key.k", "used kick", "cb.look_back" to "key.q pad.rs", "cb.kick" to "key.k pad.b"),
    Step("look_back 1", "key.e", "done", "cb.look_back" to "key.e pad.rs"))
val defaults = mapOf("cb.steer" to "key.d key.a key.right key.left axis.left_x.pos", "cb.run" to "key.w key.s key.up key.down axis.left_y.neg",
    "cb.tuck" to "key.w key.up axis.rt", "cb.jump" to "key.space pad.a", "cb.throw" to "key.j mouse.left pad.x pad.rb", "cb.kick" to "key.k pad.b", "cb.look_back" to "key.q pad.rs")
var step = 0
var press = 0

fun bound(ctx: ScriptContext, action: String) = ctx.controls.action(action)?.bindings?.joinToString(" ") { it.code }
fun wrong(ctx: ScriptContext, want: Map<String, String>) = want.filter { bound(ctx, it.key) != it.value }.map { "${it.key} ${bound(ctx, it.key)}" }

onCreate { ctx ->
    ctx.events.on("controls.listening") { m ->
        val map = m as Map<*, *>
        val button = "${map["row"]} ${map["column"]}"
        val want = steps.getOrNull(step)
        if (button != want?.button) ctx.log.error("TEST Controls: FAIL step $step waits on $button, want ${want?.button}")
        press = 5
    }
    ctx.events.on("controls.answer") { m ->
        val said = (m as Map<*, *>)["message"].toString()
        if (said == "reset_done") {
            val bad = wrong(ctx, defaults)
            if (step == steps.size && bad.isEmpty()) ctx.log.info("TEST Controls: PASS reset")
            else ctx.log.error("TEST Controls: FAIL reset after $step of ${steps.size} steps: $bad")
            return@on
        }
        val s = steps.getOrNull(step++) ?: return@on
        val bad = wrong(ctx, s.bound.toMap())
        val named = (m["args"] as List<*>).getOrNull(1).toString().removePrefix("@controls.name.")
        val full = if (said == "used") "used $named" else said
        val shown = ctx.scene.find("ControlsMessage")?.getComponent(ScriptUiText::class)
        if (full == s.message && bad.isEmpty() && shown?.visible == true && shown.key == "controls.$said")
            ctx.log.info("TEST Controls: PASS step $step ${s.button} ${s.code} $full")
        else ctx.log.error("TEST Controls: FAIL step $step ${s.button} ${s.code}: $full, want ${s.message}; $bad; shown ${shown?.key}")
    }
}

onUpdate { ctx, _ ->
    if (press > 0 && --press == 0) steps.getOrNull(step)?.let { ctx.events.emit("controls.press", it.code) }
}
