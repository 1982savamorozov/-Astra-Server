package com.atomgroup.astraserver.vaultlab;

import java.security.SecureRandom;
import java.util.Arrays;
import java.util.UUID;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;

public final class VaultFormatCheck {
    interface Attempt { void run() throws Exception; }
    static void check(boolean ok) { if (!ok) throw new AssertionError("CHECK_FAILED"); }
    static void reject(Attempt attempt) throws Exception {
        try { attempt.run(); } catch (java.security.GeneralSecurityException | IllegalArgumentException expected) { return; }
        throw new AssertionError("EXPECTED_REJECTION");
    }
    public static void main(String[] args) throws Exception {
        byte[] pin = VaultFormat.testPin(1);
        UUID id = UUID.randomUUID();
        VaultFormat.Profile p = new VaultFormat.Profile(id, "debian", "127.0.0.1", 2222, "astra", pin);
        KeyGenerator kg = KeyGenerator.getInstance("AES"); kg.init(256);
        SecretKey key = kg.generateKey();
        byte[] plain = new byte[128]; new SecureRandom().nextBytes(plain);
        byte[] sealed = VaultFormat.seal(key, p, plain);
        check(Arrays.equals(plain, VaultFormat.open(key, p, sealed)));
        check(!Arrays.equals(sealed, VaultFormat.seal(key, p, plain)));
        reject(() -> VaultFormat.open(kg.generateKey(), p, sealed));
        reject(() -> VaultFormat.open(key, new VaultFormat.Profile(UUID.randomUUID(), "debian", "127.0.0.1", 2222, "astra", pin), sealed));
        reject(() -> VaultFormat.open(key, new VaultFormat.Profile(id, "termux", "127.0.0.1", 2222, "astra", pin), sealed));
        reject(() -> VaultFormat.open(key, new VaultFormat.Profile(id, "debian", "127.0.0.2", 2222, "astra", pin), sealed));
        reject(() -> VaultFormat.open(key, new VaultFormat.Profile(id, "debian", "127.0.0.1", 2223, "astra", pin), sealed));
        reject(() -> VaultFormat.open(key, new VaultFormat.Profile(id, "debian", "127.0.0.1", 2222, "other", pin), sealed));
        reject(() -> VaultFormat.open(key, new VaultFormat.Profile(id, "debian", "127.0.0.1", 2222, "astra", VaultFormat.testPin(2)), sealed));
        byte[] modified = sealed.clone(); modified[modified.length-1] ^= 1;
        reject(() -> VaultFormat.open(key, p, modified));
        reject(() -> VaultFormat.open(key, p, Arrays.copyOf(sealed, 20)));
        reject(() -> VaultFormat.open(key, p, new byte[VaultFormat.MAX_ENVELOPE+1]));
        reject(() -> VaultFormat.seal(key, p, new byte[0]));
        reject(() -> VaultFormat.seal(key, p, new byte[VaultFormat.MAX_SECRET+1]));
        reject(() -> new VaultFormat.Profile(id, "debian", "a\nother", 2222, "astra", pin));
        reject(() -> new VaultFormat.Profile(id, "debian", "127.0.0.1", 0, "astra", pin));
        reject(() -> new VaultFormat.Profile(id, "debian", "127.0.0.1", 2222, "astra", new byte[51]));
        byte[] before = p.aad(); pin[50] ^= 1; check(Arrays.equals(before, p.aad()));
        Arrays.fill(plain, (byte) 0);
        System.out.println("VAULT_FORMAT_PASS checks=18");
    }
}
