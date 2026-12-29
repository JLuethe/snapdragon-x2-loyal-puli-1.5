
// Included at the end of ggml-cpu/arch/arm/quants.c after Loyal's patch.
#if defined(__ARM_FEATURE_DOTPROD)
static inline int trit_dot16(uint8x16_t q, const int8_t * a) {
    // floor(3*q / 256) - 1 equals (q >= 171) - (q < 86).
    const uint8x16_t t = vsubq_u8(vcltq_u8(q, vdupq_n_u8(86)), vcgeq_u8(q, vdupq_n_u8(171)));
    return vaddvq_s32(vdotq_s32(vdupq_n_s32(0), vreinterpretq_s8_u8(t), vld1q_s8(a)));
}
#endif

void ggml_vec_dot_tq1_g_q8_K(int n, float * GGML_RESTRICT s, size_t bs,
        const void * GGML_RESTRICT vx, size_t bx, const void * GGML_RESTRICT vy, size_t by, int nrc) {
#if defined(__ARM_FEATURE_DOTPROD)
    assert(nrc == 1 && n % 256 == 0);
    UNUSED(bs); UNUSED(bx); UNUSED(by); UNUSED(nrc);
    const block_tq1_g * x = vx;
    const block_q8_K * y = vy;
    float total = 0;
    static const uint8_t powers[16] = {1,1,1,1,3,3,3,3,9,9,9,9,27,27,27,27};
    for (int i = 0; i < n/256; ++i) {
        const int8_t * a = y[i].qs;
        uint8x16_t lo = vld1q_u8(x[i].qs);
        uint8x16_t hi = vld1q_u8(x[i].qs+16);
        uint8x16_t end = vld1q_u8(x[i].qs+32);
        int dots[16];
        #pragma GCC unroll 5
        for (int j = 0; j < 5; ++j) {
            dots[2*j] = trit_dot16(lo, a+32*j);
            dots[2*j+1] = trit_dot16(hi, a+32*j+16);
            dots[10+j] = trit_dot16(end, a+160+16*j);
            lo = vmulq_u8(lo, vdupq_n_u8(3));
            hi = vmulq_u8(hi, vdupq_n_u8(3));
            end = vmulq_u8(end, vdupq_n_u8(3));
        }
        uint32_t tail;
        memcpy(&tail, x[i].qh, sizeof(tail));
        dots[15] = trit_dot16(vmulq_u8(vreinterpretq_u8_u32(vdupq_n_u32(tail)), vld1q_u8(powers)), a+240);
        // Preserve the publisher's accumulation order within each 128-weight group.
        float acc[2] = {0,0};
        #pragma GCC unroll 16
        for (int j = 0; j < 16; ++j) {
            unsigned gain = (x[i].g[j/4] >> (2*(j%4))) & 3;
            acc[j/8] += tq1_g_gain_cpu[gain] * (float)dots[j];
        }
        total += y[i].d * (tq1_g_scale_cpu[x[i].s[0]] * acc[0] + tq1_g_scale_cpu[x[i].s[1]] * acc[1]);
    }
    *s = total;
#else
    ggml_vec_dot_tq1_g_q8_K_generic(n,s,bs,vx,bx,vy,by,nrc);
#endif
}
