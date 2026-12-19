package com.atomgroup.astraserver.vaultlab;

import android.content.Context;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.security.GeneralSecurityException;
import java.security.Key;
import java.security.KeyStore;
import java.util.Arrays;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;

/** Isolated candidate: single app process, immutable enrollment, no automatic key repair. */
final class VaultStore {
    private static final Object LOCK = new Object();
    final Path root;

    VaultStore(Context context) throws IOException {
        root = context.getNoBackupFilesDir().toPath().resolve("astra-vault-v1");
        Files.createDirectories(root);
        if (!Files.isDirectory(root, LinkOption.NOFOLLOW_LINKS))
            throw new IOException("VAULT_DIRECTORY_INVALID");
    }
    static KeyStore keys() throws GeneralSecurityException, IOException {
        KeyStore ks = KeyStore.getInstance("AndroidKeyStore");
        ks.load(null);
        return ks;
    }
    static String alias(VaultFormat.Profile p) { return "astra.vault.v1." + p.id; }
    Path file(VaultFormat.Profile p) { return root.resolve(p.id + ".enc"); }
    Path pending(VaultFormat.Profile p) { return root.resolve(p.id + ".pending"); }
    static boolean exists(Path p) { return Files.exists(p, LinkOption.NOFOLLOW_LINKS); }

    void enroll(VaultFormat.Profile p, byte[] secret) throws GeneralSecurityException, IOException {
        if (secret == null || secret.length < 1 || secret.length > VaultFormat.MAX_SECRET)
            throw new IllegalArgumentException("INVALID_SECRET_SIZE");
        synchronized (LOCK) {
            if (exists(file(p)) || exists(pending(p)) || keys().containsAlias(alias(p)))
                throw new GeneralSecurityException("PROFILE_ALREADY_PRESENT_OR_INCOMPLETE");
            KeyGenerator generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
            generator.init(new KeyGenParameterSpec.Builder(alias(p),
                    KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                    .setKeySize(256)
                    .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                    .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                    .setRandomizedEncryptionRequired(true)
                    .setUserAuthenticationRequired(false)
                    .build());
            SecretKey key = generator.generateKey();
            if (key.getEncoded() != null) throw new GeneralSecurityException("EXPORTABLE_WRAPPING_KEY");
            byte[] encrypted = VaultFormat.seal(key, p, secret);
            // Any interrupted write leaves an incomplete enrollment; only explicit delete can clear it.
            Files.createFile(pending(p));
            try (FileOutputStream stream = new FileOutputStream(pending(p).toFile())) {
                stream.write(encrypted);
                stream.getFD().sync();
            }
            Files.move(pending(p), file(p), StandardCopyOption.ATOMIC_MOVE);
            byte[] stored = load(p);
            try {
                if (!java.security.MessageDigest.isEqual(stored, secret))
                    throw new GeneralSecurityException("ENROLLMENT_READBACK_FAILED");
            } finally { Arrays.fill(stored, (byte) 0); }
        }
    }

    /** Caller owns returned plaintext and must zero it after use. */
    byte[] load(VaultFormat.Profile p) throws GeneralSecurityException, IOException {
        synchronized (LOCK) {
            if (exists(pending(p)) || !Files.isRegularFile(file(p), LinkOption.NOFOLLOW_LINKS))
                throw new GeneralSecurityException("PROFILE_UNAVAILABLE");
            Key key = keys().getKey(alias(p), null);
            if (!(key instanceof SecretKey) || !"AES".equals(key.getAlgorithm()) || key.getEncoded() != null)
                throw new GeneralSecurityException("WRAPPING_KEY_UNAVAILABLE");
            byte[] buf = new byte[VaultFormat.MAX_ENVELOPE + 1];
            int n = 0;
            try (InputStream input = Files.newInputStream(file(p), LinkOption.NOFOLLOW_LINKS)) {
                while (n < buf.length) {
                    int read = input.read(buf, n, buf.length - n);
                    if (read < 0) break;
                    if (read == 0) throw new IOException("READ_STALLED");
                    n += read;
                }
            }
            if (n > VaultFormat.MAX_ENVELOPE) throw new GeneralSecurityException("ENVELOPE_TOO_LARGE");
            return VaultFormat.open((SecretKey) key, p, Arrays.copyOf(buf, n));
        }
    }

    /** Local revocation: destroy wrapping key first, then remove encrypted and pending files. */
    void delete(VaultFormat.Profile p) throws GeneralSecurityException, IOException {
        synchronized (LOCK) {
            KeyStore ks = keys();
            if (ks.containsAlias(alias(p))) ks.deleteEntry(alias(p));
            if (keys().containsAlias(alias(p))) throw new GeneralSecurityException("KEY_DELETE_FAILED");
            Files.deleteIfExists(file(p));
            Files.deleteIfExists(pending(p));
            if (exists(file(p)) || exists(pending(p))) throw new IOException("FILE_DELETE_FAILED");
        }
    }
}
