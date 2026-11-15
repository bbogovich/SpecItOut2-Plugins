package {{bundle}}.core

import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/** Domain state and logic: no Android import, tested on the JVM. The UI observes [state]. */
class GreetingModel(name: String = "{{name}}") {
    private val _state = MutableStateFlow(greetingFor(name))
    val state: StateFlow<String> = _state.asStateFlow()

    fun rename(name: String) {
        _state.value = greetingFor(name)
    }

    companion object {
        fun greetingFor(name: String): String = name.trim().let { if (it.isEmpty()) "Hello" else "Hello, $it" }
    }
}
