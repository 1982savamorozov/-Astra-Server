plugins { id("com.android.application") }
android {
    namespace = "com.atomgroup.astraserver.vaultlab"
    compileSdk = 36
    defaultConfig {
        applicationId = "com.atomgroup.astraserver.vaultlab"
        minSdk = 28
        targetSdk = 36
        versionCode = 1
        versionName = "1-lab"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}
