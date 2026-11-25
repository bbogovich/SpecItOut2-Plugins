package {{bundle}}

import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.test.ext.junit.runners.AndroidJUnit4
import {{bundle}}.core.GreetingModel
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** UI test on a device or emulator: only for flows a requirement names. */
@RunWith(AndroidJUnit4::class)
class GreetingScreenTest {
    @get:Rule
    val compose = createComposeRule()

    @Test
    fun showsTheGreeting() {
        compose.setContent { GreetingScreen(GreetingModel("Ada")) }
        compose.onNodeWithText("Hello, Ada").assertExists()
    }
}
