// The library: its public API is what :reference and every consumer see (policy impl-library).
plugins {
    alias(libs.plugins.android.library)
}

android {
    namespace = "{{bundle}}"
    compileSdk = 36

    defaultConfig {
        minSdk = 26
        consumerProguardFiles("consumer-rules.pro")
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    lint {
        warningsAsErrors = true
        abortOnError = true
    }
}

kotlin {
    // Every public declaration states its visibility and type: the API is deliberate.
    explicitApi()
}

// Lockfiles (gradle.lockfile) are committed: refresh with `./gradlew dependencies --write-locks`.
dependencyLocking { lockAllConfigurations() }

dependencies {
    // No runtime dependencies: each one is passed on to every consumer.
    testImplementation(kotlin("test"))
}
