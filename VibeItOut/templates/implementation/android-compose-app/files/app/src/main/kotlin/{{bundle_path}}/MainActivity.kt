package {{bundle}}

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import {{bundle}}.core.GreetingModel

/** The single activity: hosts Compose and nothing else (policy impl-android). */
class MainActivity : ComponentActivity() {
    private val model = GreetingModel()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent { MaterialTheme { GreetingScreen(model) } }
    }
}

@Composable
fun GreetingScreen(model: GreetingModel) {
    val greeting by model.state.collectAsStateWithLifecycle()
    Scaffold(modifier = Modifier.fillMaxSize()) { padding ->
        Text(
            text = greeting,
            style = MaterialTheme.typography.headlineMedium,
            modifier = Modifier.padding(padding).semantics { heading() },
        )
    }
}
