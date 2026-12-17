// Title screen: Start race opens Bluebird Bowl, Quit closes the game (or stops editor Play).
// @param raceScene: String = Bluebird

onCreate { ctx ->
    ctx.saves.data["result"] = null
    ctx.events.on("ui.clicked") { click ->
        when ((click as ScriptUiClick).entity.name) {
            "StartButton" -> ctx.scene.load(ctx.properties["raceScene"] ?: "Bluebird")
            "QuitButton" -> ctx.game.quit()
        }
    }
}
