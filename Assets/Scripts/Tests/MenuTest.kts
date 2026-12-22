// TEST Menu: each page of the home menu (Test_Board: a copy of Title with a fake leaderboard). Whenever Title.kts opens a
// page, five frames later exactly that page's panel shows and its button has the focus; then it logs
//   TEST Menu: PASS page <page> focus <button>
// The scenarios menu-*.scenario.json press the buttons and list the lines they expect.
// Events in: title.page.

val panels = mapOf("Main" to "MainPanel", "Play" to "PlayPanel", "Mountains" to "MountainPanel",
    "Tutorial" to "TutorialPanel", "Board" to "BoardPanel", "Options" to "PauseMenu", "Controls" to "ControlsPanel",
    "Online" to "OnlinePanel", "Standing" to "StandingPanel", "Lobby" to "LobbyPanel")
var page = ""
var button = ""
var wait = 0

fun ui(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiElement::class)

onCreate { ctx ->
    ctx.events.on("title.page") { m ->
        val map = m as? Map<*, *> ?: return@on
        page = map["page"].toString()
        button = map["focus"].toString()
        wait = 5
    }
}

onUpdate { ctx, _ ->
    if (page.isEmpty()) {            // Title.kts opened its first page before this script existed
        page = "Main"
        button = "PlayButton"
        wait = 5
    }
    if (wait > 0 && --wait == 0) {
        if (page == "Mountains") ctx.saves.delete("menu_test")   // one `skate test` keeps the slots of earlier scenarios
        (ctx.saves.data["volume.expected"] as? Number)?.toInt()?.let { expected ->       // coming from VolumeTest.kts
            val volume = Math.round(ctx.game.masterVolume * 100)
            if (volume == expected) ctx.log.info("TEST Volume: PASS $volume restored")
            else ctx.log.error("TEST Volume: FAIL $volume, expected $expected")
            ctx.saves.data["volume.expected"] = null
            ctx.saves.delete("menu_test")
            ctx.game.masterVolume = 1f
        }
        val shown = panels.filter { ui(ctx, it.value)?.visible == true }.keys
        val focused = ui(ctx, button)?.focused == true
        if (shown == setOf(page) && focused) ctx.log.info("TEST Menu: PASS page $page focus $button")
        else ctx.log.error("TEST Menu: FAIL page $page: shown $shown, $button focused $focused")
    }
}
