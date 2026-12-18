package com.atomgroup.astraserver.cryptolab;

import android.app.Activity;
import android.app.Instrumentation;
import android.os.Build;
import android.os.Bundle;
import com.jcraft.jsch.JSch;
import com.jcraft.jsch.SignatureEdDSA;
import com.jcraft.jsch.XDH;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.Security;
import java.util.Arrays;

public final class CryptoProbe extends Instrumentation {
    @Override public void onCreate(Bundle arguments) {
        super.onCreate(arguments);
        start();
    }
    private static void require(boolean valid) {
        if (!valid) throw new IllegalStateException("PROBE_ASSERTION");
    }
    private static byte[] hex(String s) {
        byte[] bytes = new byte[s.length() / 2];
        for (int i = 0; i < bytes.length; i++) {
            bytes[i] = (byte) Integer.parseInt(s.substring(2*i, 2*i+2), 16);
        }
        return bytes;
    }
    private static <T> T configured(String name, Class<T> type) throws Exception {
        return Class.forName(JSch.getConfig(name)).asSubclass(type).getDeclaredConstructor().newInstance();
    }
    private static byte[] framed(byte[] sig) {
        byte[] alg = "ssh-ed25519".getBytes(StandardCharsets.US_ASCII);
        return ByteBuffer.allocate(8 + alg.length + sig.length).putInt(alg.length)
                .put(alg).putInt(sig.length).put(sig).array();
    }
    private static boolean verify(byte[] pub, byte[] sig, byte[] message) throws Exception {
        SignatureEdDSA verifier = configured("ssh-ed25519", SignatureEdDSA.class);
        verifier.init();
        verifier.setPubKey(pub);
        verifier.update(message);
        return verifier.verify(framed(sig));
    }
    @Override public void onStart() {
        Bundle result = new Bundle();
        String phase = "INIT";
        try {
            String[] before = Arrays.stream(Security.getProviders())
                    .map(java.security.Provider::getName).toArray(String[]::new);
            // Isolated process only; use JSch's upstream lightweight BC implementations.
            // Never install, remove or replace an Android Security provider.
            JSch.setConfig("ssh-ed25519", "com.jcraft.jsch.bc.SignatureEd25519");
            JSch.setConfig("xdh", "com.jcraft.jsch.bc.XDH");
            phase = "RFC8032";
            byte[] seed = hex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60");
            byte[] pub = hex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a");
            byte[] expected = hex("e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb"
                    + "8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b");
            SignatureEdDSA signer = configured("ssh-ed25519", SignatureEdDSA.class);
            signer.init();
            signer.setPrvKey(seed);
            signer.update(new byte[0]);
            byte[] signature = signer.sign();
            require(MessageDigest.isEqual(signature, expected));
            require(verify(pub, signature, new byte[0]));
            require(!verify(pub, signature, new byte[]{1}));
            signature[0] ^= 1;
            require(!verify(pub, signature, new byte[0]));
            Arrays.fill(seed, (byte) 0);
            phase = "X25519";
            XDH alice = configured("xdh", XDH.class);
            XDH bob = configured("xdh", XDH.class);
            alice.init("X25519", 32);
            bob.init("X25519", 32);
            byte[] sa = alice.getSecret(bob.getQ());
            byte[] sb = bob.getSecret(alice.getQ());
            require(sa.length == 32 && MessageDigest.isEqual(sa, sb)
                    && !MessageDigest.isEqual(sa, new byte[32]));
            boolean rejected = false;
            try { alice.getSecret(new byte[32]); } catch (Exception ex) { rejected = true; }
            require(rejected);
            Arrays.fill(sa, (byte) 0);
            Arrays.fill(sb, (byte) 0);
            phase = "PROVIDER_REGISTRY";
            String[] after = Arrays.stream(Security.getProviders())
                    .map(java.security.Provider::getName).toArray(String[]::new);
            require(Arrays.equals(before, after));
            result.putString("stream", "\nASTRA_ANDROID_CRYPTO_PASS api=" + Build.VERSION.SDK_INT + " checks=7\n");
            finish(Activity.RESULT_OK, result);
        } catch (Exception | LinkageError error) {
            result.putString("stream", "\nASTRA_ANDROID_CRYPTO_FAIL phase=" + phase
                    + " class=" + error.getClass().getSimpleName() + "\n");
            finish(Activity.RESULT_CANCELED, result);
        }
    }
}
