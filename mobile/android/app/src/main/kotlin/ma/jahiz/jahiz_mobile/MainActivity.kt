package ma.jahiz.jahiz_mobile

import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.AtomicFile
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.io.File
import java.security.KeyStore
import java.security.MessageDigest
import java.util.concurrent.Executors
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

class MainActivity : FlutterActivity() {
    private val executor = Executors.newSingleThreadExecutor()

    override fun configureFlutterEngine(engine: FlutterEngine) {
        super.configureFlutterEngine(engine)
        MethodChannel(engine.dartExecutor.binaryMessenger, "jahiz/private_store").setMethodCallHandler { call, reply ->
            val scope = call.argument<String>("scope")
            if (scope == null || call.method !in listOf("read", "write")) {
                reply.notImplemented()
                return@setMethodCallHandler
            }
            executor.execute {
                try {
                    val hash = MessageDigest.getInstance("SHA-256").digest(scope.toByteArray())
                        .joinToString("") { "%02x".format(it) }
                    val file = AtomicFile(File(noBackupFilesDir, "account-$hash"))
                    val cipher = Cipher.getInstance("AES/GCM/NoPadding")
                    val value = if (call.method == "read") {
                        val bytes = try { file.readFully() } catch (_: java.io.FileNotFoundException) { null }
                        bytes?.let {
                            cipher.init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, it.copyOfRange(0, 12)))
                            cipher.updateAAD(scope.toByteArray())
                            cipher.doFinal(it.copyOfRange(12, it.size)).decodeToString()
                        }
                    } else {
                        cipher.init(Cipher.ENCRYPT_MODE, key())
                        cipher.updateAAD(scope.toByteArray())
                        val bytes = cipher.iv + cipher.doFinal(requireNotNull(call.argument<String>("data")).toByteArray())
                        val stream = file.startWrite()
                        try {
                            stream.write(bytes)
                            file.finishWrite(stream)
                        } catch (e: Exception) {
                            file.failWrite(stream)
                            throw e
                        }
                        null
                    }
                    runOnUiThread { reply.success(value) }
                } catch (_: Exception) {
                    runOnUiThread { reply.error("storage", "تعذر فتح التخزين المحمي", null) }
                }
            }
        }
    }

    private fun key(): SecretKey {
        val alias = "jahiz-private-records-v1"
        val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (store.getKey(alias, null) as? SecretKey)?.let { return it }
        val generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        generator.init(KeyGenParameterSpec.Builder(alias, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build())
        return generator.generateKey()
    }

    override fun onDestroy() {
        executor.shutdown()
        super.onDestroy()
    }
}
