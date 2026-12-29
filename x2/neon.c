
// Four independent planes share the same 64-byte cache line when aligned.
void ggml_vec_dot_q2_x2_q8_K(int n, float *s, size_t bs, const void *vx, size_t bx,
                             const void *vy, size_t by, int nrc) {
    GGML_ASSERT(nrc==1 && n%256==0);
    UNUSED(bs); UNUSED(bx); UNUSED(by);
    const uint8_t *x=vx;
    const block_q8_K *y=vy;
    float total=0;
    for (int i=0;i<n/256;i++,x+=70) {
        int dots[16];
#if defined(__ARM_FEATURE_DOTPROD)
        for (int j=0;j<4;j++) {
            uint8x16_t q=vld1q_u8(x+16*j);
            for (int p=0;p<4;p++) {
                int g=j+4*p;
                int8x16_t t=vreinterpretq_s8_u8(vsubq_u8(vandq_u8(q,vdupq_n_u8(3)),vdupq_n_u8(1)));
                dots[g]=vaddvq_s32(vdotq_s32(vdupq_n_s32(0),t,vld1q_s8(y[i].qs+16*g)));
                q=vshrq_n_u8(q,2);
            }
        }
#else
        for (int j=0;j<16;j++) {
            dots[j]=0;
            for (int k=16*j;k<16*j+16;k++)
                dots[j]+=(((x[k%64]>>(2*(k/64)))&3)-1)*y[i].qs[k];
        }
#endif
        float acc[2]={0,0};
        for (int j=0;j<16;j++) {
            int idx=(x[64+j/4]>>(2*(j%4)))&3;
            acc[j/8]+=tq1_g_gain_cpu[idx]*(float)dots[j];
        }
        total+=y[i].d*(tq1_g_scale_cpu[x[68]]*acc[0]+tq1_g_scale_cpu[x[69]]*acc[1]);
    }
    *s=total;
}
