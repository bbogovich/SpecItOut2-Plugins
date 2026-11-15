package {{bundle}}.core

import kotlin.test.Test
import kotlin.test.assertEquals

class GreetingModelTest {
    @Test
    fun greetsByName() {
        assertEquals("Hello, Ada", GreetingModel.greetingFor(" Ada "))
    }

    @Test
    fun renameUpdatesState() {
        val model = GreetingModel()
        model.rename("")
        assertEquals("Hello", model.state.value)
    }
}
