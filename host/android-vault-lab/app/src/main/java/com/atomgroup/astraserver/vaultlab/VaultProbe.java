package com.atomgroup.astraserver.vaultlab;

import android.app.Activity;
import android.app.Instrumentation;
import android.os.Build;
import android.os.Bundle;
import java.io.IOException;
import java.nio.file.Files;
import java.security.GeneralSecurityException;
import java.security.Key;
import java.util.Arrays;
import java.util.UUID;

public final class VaultProbe extends Instrumentation {
    private static final UUID A = UUID.fromString("5b07bef0-59be-43fa-9235-1ee3c1f52001");
    private static final UUID B = UUID.fromString("5b07bef0-59be-43fa-9235-1ee3c1f52002");
    private static final UUID C = UUID.fromString("5b07bef0-59be-43fa-9235-1ee3c1f52003");
    private String mode;
    private String phase = "INIT";
    private int checks;
    interface Attempt { void run() throws Exception; }

    @Override public void onCreate(Bundle arguments) {
        super.onCreate(arguments);
        mode = arguments == null ? "" : arguments.getString("phase", "");
        start();
    }
    private void check(boolean value) {
        if (!value) throw new IllegalStateException("PROBE_ASSERTION");
        checks++;
    }
    private static void rejected(Attempt attempt) throws Exception {
        try { attempt.run(); }
        catch (GeneralSecurityException | IOException expected) { return; }
        throw new IllegalStateException("EXPECTED_REJECTION");
    }
    private static VaultFormat.Profile profile(UUID id) {
        return new VaultFormat.Profile(id, "debian", "127.0.0.1", 2222, "astra", VaultFormat.testPin(1));
    }
    private static boolean same(VaultStore store, VaultFormat.Profile p, byte[] expected) throws Exception {
        byte[] decoded = store.load(p);
        try { return Arrays.equals(decoded, expected); }
        finally { Arrays.fill(decoded, (byte) 0); }
    }
    private static boolean contains(byte[] data, byte[] value) {
        outer: for (int i = 0; i <= data.length - value.length; i++) {
            for (int j = 0; j < value.length; j++) if (data[i+j] != value[j]) continue outer;
            return true;
        }
        return false;
    }
    private static boolean opaque(VaultFormat.Profile p) throws Exception {
        Key key = VaultStore.keys().getKey(VaultStore.alias(p), null);
        return key != null && "AES".equals(key.getAlgorithm()) && key.getEncoded() == null;
    }
    private void corrupted(VaultStore s, VaultFormat.Profile p, byte[] original, byte[] replacement) throws Exception {
        try {
            Files.write(s.file(p), replacement);
            rejected(() -> s.load(p));
        } finally { Files.write(s.file(p), original); }
        check(true);
    }
    @Override public void onStart() {
        Bundle result = new Bundle();
        // Public deterministic test bytes, not a private SSH key.
        byte[] fixture = new byte[128];
        for (int i = 0; i < fixture.length; i++) fixture[i] = (byte) (i ^ 0x6a);
        try {
            VaultStore s = new VaultStore(getTargetContext());
            VaultFormat.Profile a = profile(A), b = profile(B), c = profile(C);
            if ("enroll".equals(mode)) {
                phase = "ENROLL";
                s.enroll(a, fixture);
                s.enroll(b, fixture);
                check(opaque(a) && opaque(b));
                phase = "CIPHERTEXT";
                byte[] ea = Files.readAllBytes(s.file(a)), eb = Files.readAllBytes(s.file(b));
                check(!Arrays.equals(ea, eb) && !contains(ea, fixture) && !contains(eb, fixture));
                phase = "DUPLICATE";
                rejected(() -> s.enroll(a, fixture));
                check(Arrays.equals(ea, Files.readAllBytes(s.file(a))));
                phase = "STAGING";
                check(!VaultStore.exists(s.pending(a)) && !VaultStore.exists(s.pending(b)));
            } else if ("verify".equals(mode)) {
                phase = "REOPEN";
                check(same(s, a, fixture) && same(s, b, fixture));
                phase = "SCOPE";
                rejected(() -> s.load(new VaultFormat.Profile(A, "termux", "127.0.0.1", 2222, "astra", VaultFormat.testPin(1))));
                check(true);
                phase = "HOST";
                rejected(() -> s.load(new VaultFormat.Profile(A, "debian", "127.0.0.2", 2222, "astra", VaultFormat.testPin(1))));
                check(true);
                phase = "PORT";
                rejected(() -> s.load(new VaultFormat.Profile(A, "debian", "127.0.0.1", 2223, "astra", VaultFormat.testPin(1))));
                check(true);
                phase = "USER";
                rejected(() -> s.load(new VaultFormat.Profile(A, "debian", "127.0.0.1", 2222, "other", VaultFormat.testPin(1))));
                check(true);
                phase = "PIN";
                rejected(() -> s.load(new VaultFormat.Profile(A, "debian", "127.0.0.1", 2222, "astra", VaultFormat.testPin(2))));
                check(true);
                byte[] ea = Files.readAllBytes(s.file(a)), eb = Files.readAllBytes(s.file(b));
                phase = "SWAP";
                corrupted(s, a, ea, eb);
                phase = "TAMPER";
                byte[] changed = ea.clone(); changed[changed.length - 1] ^= 1;
                corrupted(s, a, ea, changed);
                phase = "TRUNCATED";
                corrupted(s, a, ea, Arrays.copyOf(ea, 20));
                phase = "OVERSIZE";
                corrupted(s, a, ea, new byte[VaultFormat.MAX_ENVELOPE+1]);
                phase = "KEY_LOST";
                VaultStore.keys().deleteEntry(VaultStore.alias(b));
                rejected(() -> s.load(b));
                rejected(() -> s.enroll(b, fixture));
                check(!VaultStore.keys().containsAlias(VaultStore.alias(b)) && same(s, a, fixture));
                phase = "DELETE_RESTORE";
                s.delete(a);
                rejected(() -> s.load(a));
                check(!VaultStore.exists(s.file(a)) && !VaultStore.keys().containsAlias(VaultStore.alias(a)));
                Files.write(s.file(a), ea);
                rejected(() -> s.load(a));
                rejected(() -> s.enroll(a, fixture));
                phase = "IDEMPOTENT_DELETE";
                s.delete(a); s.delete(a); s.delete(b); s.delete(b);
                check(!VaultStore.exists(s.file(a)) && !VaultStore.exists(s.file(b))
                        && !VaultStore.keys().containsAlias(VaultStore.alias(a))
                        && !VaultStore.keys().containsAlias(VaultStore.alias(b)));
                phase = "INCOMPLETE";
                Files.write(s.pending(c), new byte[]{1});
                rejected(() -> s.load(c)); rejected(() -> s.enroll(c, fixture));
                s.delete(c);
                check(!VaultStore.exists(s.pending(c)) && !VaultStore.keys().containsAlias(VaultStore.alias(c)));
            } else throw new IllegalArgumentException("INVALID_PHASE");
            int expected = "enroll".equals(mode) ? 4 : 14;
            if (checks != expected) throw new IllegalStateException("CHECK_COUNT_MISMATCH");
            result.putString("stream", "\nASTRA_VAULT_PASS api=" + Build.VERSION.SDK_INT
                    + " phase=" + mode + " checks=" + checks + "\n");
            finish(Activity.RESULT_OK, result);
        } catch (Exception | LinkageError error) {
            result.putString("stream", "\nASTRA_VAULT_FAIL phase=" + phase
                    + " class=" + error.getClass().getSimpleName() + "\n");
            finish(Activity.RESULT_CANCELED, result);
        } finally { Arrays.fill(fixture, (byte) 0); }
    }
}
