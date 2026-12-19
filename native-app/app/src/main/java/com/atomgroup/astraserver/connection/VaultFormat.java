package com.atomgroup.astraserver.connection;

import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.util.Arrays;
import java.util.Base64;
import java.util.Objects;
import java.util.UUID;
import javax.crypto.Cipher;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/** Versioned authenticated envelope. Uses platform AES-GCM, not custom cryptography. */
final class VaultFormat {
    static final int MAX_SECRET = 16384;
    static final int MAX_ENVELOPE = 4 + 12 + MAX_SECRET + 16;
    private static final int MAGIC = 0x41535601;
    private static final byte[] PREFIX = ByteBuffer.allocate(19).putInt(11)
            .put("ssh-ed25519".getBytes(StandardCharsets.US_ASCII)).putInt(32).array();
    static final class Profile {
        final UUID id;
        private final byte[] binding;
        Profile(UUID id, String scope, String host, int port, String user, byte[] pin) {
            this(id, scope, host, port, user, pin, false);
        }
        Profile(UUID id, String scope, String host, int port, String user, byte[] pin, boolean management) {
            this.id = Objects.requireNonNull(id);
            if (!("debian".equals(scope) || "termux".equals(scope)) || host == null
                    || !host.matches("[A-Za-z0-9][A-Za-z0-9.:-]{0,252}")
                    || port < 1 || port > 65535 || user == null
                    || !user.matches("[A-Za-z_][A-Za-z0-9_-]{0,31}")
                    || pin == null || pin.length != 51
                    || !Arrays.equals(PREFIX, Arrays.copyOf(pin, PREFIX.length))) {
                throw new IllegalArgumentException("INVALID_PROFILE");
            }
            binding = String.join("\n", management ? "astra-management-credential-v1" : "astra-credential-v1", id.toString(), scope, host,
                    Integer.toString(port), user, Base64.getEncoder().encodeToString(pin))
                    .getBytes(StandardCharsets.US_ASCII);
        }
        byte[] aad() { return binding.clone(); }
    }
    static byte[] seal(SecretKey key, Profile profile, byte[] secret) throws GeneralSecurityException {
        if (secret == null || secret.length < 1 || secret.length > MAX_SECRET)
            throw new IllegalArgumentException("INVALID_SECRET_SIZE");
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE, key);
        byte[] iv = cipher.getIV();
        if (iv == null || iv.length != 12) throw new GeneralSecurityException("INVALID_IV");
        cipher.updateAAD(profile.aad());
        byte[] ciphertext = cipher.doFinal(secret);
        if (ciphertext.length != secret.length + 16) throw new GeneralSecurityException("INVALID_CIPHERTEXT");
        return ByteBuffer.allocate(4 + 12 + ciphertext.length).putInt(MAGIC).put(iv).put(ciphertext).array();
    }
    static byte[] open(SecretKey key, Profile profile, byte[] envelope) throws GeneralSecurityException {
        if (envelope == null || envelope.length < 33 || envelope.length > MAX_ENVELOPE)
            throw new GeneralSecurityException("INVALID_ENVELOPE_SIZE");
        ByteBuffer data = ByteBuffer.wrap(envelope);
        if (data.getInt() != MAGIC) throw new GeneralSecurityException("INVALID_ENVELOPE_VERSION");
        byte[] iv = new byte[12]; data.get(iv);
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE, key, new GCMParameterSpec(128, iv));
        cipher.updateAAD(profile.aad());
        return cipher.doFinal(envelope, 16, envelope.length - 16);
    }
}
