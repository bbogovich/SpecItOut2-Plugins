// Pure Kotlin: no Android dependency, so the domain logic is tested on the JVM (policy impl-android).
plugins {
    alias(libs.plugins.kotlin.jvm)
}

kotlin {
    jvmToolchain(17)
    compilerOptions { allWarningsAsErrors.set(true) }
}

// Lockfiles (gradle.lockfile) are committed: refresh with `./gradlew dependencies --write-locks`.
dependencyLocking { lockAllConfigurations() }

dependencies {
    implementation(libs.kotlinx.coroutines.core)
    testImplementation(kotlin("test"))
    testImplementation(libs.kotlinx.coroutines.test)
}

tasks.test { useJUnitPlatform() }
