/*
 * Throwaway S2 integration smoke test for LeanCrypto.
 * Not production code and not a substitute for FIPS/ACVP or interoperability tests.
 */
#include <leancrypto.h>

#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

static int failures = 0;

#define CHECK(name, expression)                                                \
    do {                                                                       \
        int check_rc_ = (expression);                                           \
        if (check_rc_ == 0) {                                                   \
            printf("PASS: %s\n", name);                                        \
        } else {                                                                \
            printf("FAIL: %s (rc=%d)\n", name, check_rc_);                     \
            failures++;                                                         \
        }                                                                       \
    } while (0)

static int kem_secrets_equal(struct lc_kyber_ss *enc, struct lc_kyber_ss *dec)
{
    uint8_t *enc_buf = NULL;
    uint8_t *dec_buf = NULL;
    size_t enc_len = 0;
    size_t dec_len = 0;

    if (lc_kyber_ss_ptr(&enc_buf, &enc_len, enc) != 0) return 0;
    if (lc_kyber_ss_ptr(&dec_buf, &dec_len, dec) != 0) return 0;
    return enc_len > 0 && enc_len == dec_len &&
           memcmp(enc_buf, dec_buf, enc_len) == 0;
}

static int hybrid_kem_secrets_equal(struct lc_kyber_x25519_ss *enc,
                                    struct lc_kyber_x25519_ss *dec)
{
    uint8_t *enc_kyber = NULL;
    uint8_t *dec_kyber = NULL;
    uint8_t *enc_x25519 = NULL;
    uint8_t *dec_x25519 = NULL;
    size_t enc_kyber_len = 0;
    size_t dec_kyber_len = 0;
    size_t enc_x25519_len = 0;
    size_t dec_x25519_len = 0;

    if (lc_kyber_x25519_ss_ptr(&enc_kyber, &enc_kyber_len,
                               &enc_x25519, &enc_x25519_len, enc) != 0)
        return 0;
    if (lc_kyber_x25519_ss_ptr(&dec_kyber, &dec_kyber_len,
                               &dec_x25519, &dec_x25519_len, dec) != 0)
        return 0;
    return enc_kyber_len > 0 && enc_kyber_len == dec_kyber_len &&
           enc_x25519_len > 0 && enc_x25519_len == dec_x25519_len &&
           memcmp(enc_kyber, dec_kyber, enc_kyber_len) == 0 &&
           memcmp(enc_x25519, dec_x25519, enc_x25519_len) == 0;
}

static void test_ml_kem_768(struct lc_rng_ctx *rng)
{
    struct lc_kyber_pk pk;
    struct lc_kyber_sk sk;
    struct lc_kyber_ct ct;
    struct lc_kyber_ss enc_ss;
    struct lc_kyber_ss dec_ss;

    CHECK("ML-KEM-768 keypair",
          lc_kyber_keypair(&pk, &sk, rng, LC_KYBER_768));
    CHECK("ML-KEM-768 encapsulation", lc_kyber_enc(&ct, &enc_ss, &pk));
    CHECK("ML-KEM-768 decapsulation", lc_kyber_dec(&dec_ss, &ct, &sk));
    CHECK("ML-KEM-768 shared secrets match",
          kem_secrets_equal(&enc_ss, &dec_ss) ? 0 : 1);
}

static void test_hybrid_kem(struct lc_rng_ctx *rng)
{
    struct lc_kyber_x25519_pk pk;
    struct lc_kyber_x25519_sk sk;
    struct lc_kyber_x25519_ct ct;
    struct lc_kyber_x25519_ss enc_ss;
    struct lc_kyber_x25519_ss dec_ss;

    CHECK("X25519+ML-KEM-768 hybrid keypair",
          lc_kyber_x25519_keypair(&pk, &sk, rng, LC_KYBER_768));
    CHECK("X25519+ML-KEM-768 hybrid encapsulation",
          lc_kyber_x25519_enc(&ct, &enc_ss, &pk));
    CHECK("X25519+ML-KEM-768 hybrid decapsulation",
          lc_kyber_x25519_dec(&dec_ss, &ct, &sk));
    CHECK("X25519+ML-KEM-768 hybrid shared secrets match",
          hybrid_kem_secrets_equal(&enc_ss, &dec_ss) ? 0 : 1);
}

static void test_ml_dsa_65(struct lc_rng_ctx *rng)
{
    static const uint8_t msg[] = { 0x00, 0x01, 0x02 };
    static const uint8_t bad_msg[] = { 0x00, 0x01, 0x03 };
    struct lc_dilithium_pk pk;
    struct lc_dilithium_sk sk;
    struct lc_dilithium_sig sig;

    CHECK("ML-DSA-65 keypair",
          lc_dilithium_keypair(&pk, &sk, rng, LC_DILITHIUM_65));
    CHECK("ML-DSA-65 signature",
          lc_dilithium_sign(&sig, msg, sizeof(msg), &sk, rng));
    CHECK("ML-DSA-65 verification",
          lc_dilithium_verify(&sig, msg, sizeof(msg), &pk));
    CHECK("ML-DSA-65 rejects modified message",
          lc_dilithium_verify(&sig, bad_msg, sizeof(bad_msg), &pk) == -EBADMSG
              ? 0
              : 1);
}

static void test_hybrid_signature(struct lc_rng_ctx *rng)
{
    static const uint8_t msg[] = { 0x00, 0x01, 0x02 };
    static const uint8_t bad_msg[] = { 0x00, 0x01, 0x03 };
    struct lc_dilithium_ed25519_pk pk;
    struct lc_dilithium_ed25519_sk sk;
    struct lc_dilithium_ed25519_sig sig;

    CHECK("Ed25519+ML-DSA-65 hybrid keypair",
          lc_dilithium_ed25519_keypair(&pk, &sk, rng, LC_DILITHIUM_65));
    CHECK("Ed25519+ML-DSA-65 hybrid signature",
          lc_dilithium_ed25519_sign(&sig, msg, sizeof(msg), &sk, rng));
    CHECK("Ed25519+ML-DSA-65 hybrid verification",
          lc_dilithium_ed25519_verify(&sig, msg, sizeof(msg), &pk));
    CHECK("Ed25519+ML-DSA-65 hybrid rejects modified message",
          lc_dilithium_ed25519_verify(&sig, bad_msg, sizeof(bad_msg), &pk) ==
                  -EBADMSG
              ? 0
              : 1);
}

static void test_aes_256_gcm(void)
{
    static const uint8_t key[32] = {
        0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07,
        0x08, 0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x0e, 0x0f,
        0x10, 0x11, 0x12, 0x13, 0x14, 0x15, 0x16, 0x17,
        0x18, 0x19, 0x1a, 0x1b, 0x1c, 0x1d, 0x1e, 0x1f
    };
    static const uint8_t iv[12] = {
        0xa0, 0xa1, 0xa2, 0xa3, 0xa4, 0xa5,
        0xa6, 0xa7, 0xa8, 0xa9, 0xaa, 0xab
    };
    static const uint8_t plaintext[] = "open-storage S2";
    static const uint8_t aad[] = "chunk-metadata";
    uint8_t ciphertext[sizeof(plaintext) - 1];
    uint8_t decrypted[sizeof(plaintext) - 1];
    uint8_t tag[16];
    int rc;

    LC_AES_GCM_CTX_ON_STACK(ctx);

    rc = lc_aead_setkey(ctx, key, sizeof(key), iv, sizeof(iv));
    CHECK("AES-256-GCM setkey", rc);
    rc = lc_aead_encrypt(ctx, plaintext, ciphertext, sizeof(ciphertext),
                         aad, sizeof(aad) - 1, tag, sizeof(tag));
    CHECK("AES-256-GCM encryption", rc < 0 ? rc : 0);
    lc_aead_zero(ctx);

    rc = lc_aead_setkey(ctx, key, sizeof(key), iv, sizeof(iv));
    CHECK("AES-256-GCM setkey for decryption", rc);
    rc = lc_aead_decrypt(ctx, ciphertext, decrypted, sizeof(decrypted),
                         aad, sizeof(aad) - 1, tag, sizeof(tag));
    CHECK("AES-256-GCM decryption", rc);
    CHECK("AES-256-GCM plaintext round trip",
          memcmp(plaintext, decrypted, sizeof(decrypted)) == 0 ? 0 : 1);
    lc_aead_zero(ctx);

    rc = lc_aead_setkey(ctx, key, sizeof(key), iv, sizeof(iv));
    CHECK("AES-256-GCM setkey for negative test", rc);
    tag[0] ^= 0x01;
    rc = lc_aead_decrypt(ctx, ciphertext, decrypted, sizeof(decrypted),
                         aad, sizeof(aad) - 1, tag, sizeof(tag));
    CHECK("AES-256-GCM rejects tampered tag", rc == 0 ? 1 : 0);
    lc_aead_zero(ctx);
}

static void test_chacha20_poly1305(void)
{
    static const uint8_t key[32] = {
        0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07,
        0x08, 0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x0e, 0x0f,
        0x10, 0x11, 0x12, 0x13, 0x14, 0x15, 0x16, 0x17,
        0x18, 0x19, 0x1a, 0x1b, 0x1c, 0x1d, 0x1e, 0x1f
    };
    static const uint8_t nonce[12] = {
        0xb0, 0xb1, 0xb2, 0xb3, 0xb4, 0xb5,
        0xb6, 0xb7, 0xb8, 0xb9, 0xba, 0xbb
    };
    static const uint8_t plaintext[] = "open-storage S2";
    static const uint8_t aad[] = "chunk-metadata";
    uint8_t ciphertext[sizeof(plaintext) - 1];
    uint8_t decrypted[sizeof(plaintext) - 1];
    uint8_t tag[16];
    int rc;

    LC_CHACHA20_POLY1305_CTX_ON_STACK(ctx);

    rc = lc_aead_setkey(ctx, key, sizeof(key), nonce, sizeof(nonce));
    CHECK("ChaCha20-Poly1305 setkey", rc);
    rc = lc_aead_encrypt(ctx, plaintext, ciphertext, sizeof(ciphertext),
                         aad, sizeof(aad) - 1, tag, sizeof(tag));
    CHECK("ChaCha20-Poly1305 encryption", rc < 0 ? rc : 0);
    lc_aead_zero(ctx);

    rc = lc_aead_setkey(ctx, key, sizeof(key), nonce, sizeof(nonce));
    CHECK("ChaCha20-Poly1305 setkey for decryption", rc);
    rc = lc_aead_decrypt(ctx, ciphertext, decrypted, sizeof(decrypted),
                         aad, sizeof(aad) - 1, tag, sizeof(tag));
    CHECK("ChaCha20-Poly1305 decryption", rc);
    CHECK("ChaCha20-Poly1305 plaintext round trip",
          memcmp(plaintext, decrypted, sizeof(decrypted)) == 0 ? 0 : 1);
    lc_aead_zero(ctx);
}

int main(void)
{
    struct lc_rng_ctx *rng = NULL;

    lc_rng_check(&rng);
    if (rng == NULL) {
        fprintf(stderr, "FAIL: no LeanCrypto RNG available\n");
        return 1;
    }

    test_ml_kem_768(rng);
    test_hybrid_kem(rng);
    test_ml_dsa_65(rng);
    test_hybrid_signature(rng);
    test_aes_256_gcm();
    test_chacha20_poly1305();

    if (failures != 0) {
        printf("S2 LeanCrypto smoke test: %d failure(s)\n", failures);
        return 1;
    }
    printf("S2 LeanCrypto smoke test: all checks passed\n");
    return 0;
}
