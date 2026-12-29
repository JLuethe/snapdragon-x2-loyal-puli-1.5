// Standalone paired-row prototype for the 6656-wide FFN gate.
// Each Q8_K activation vector feeds two SDOT instructions.
#include <arm_neon.h>
static int paired(void){
    float result[N]={0};
    for(int r=0;r<N;r+=2){
        for(int i=0;i<B;i++){
            int32_t dots[2][16];
            for(int j=0;j<4;j++){
                uint8x16_t q[2]={vld1q_u8(weights[r][i]+16*j),
                                vld1q_u8(weights[r+1][i]+16*j)};
                for(int plane=0;plane<4;plane++){
                    int g=4*plane+j;
                    int8x16_t a=vreinterpretq_s8_u8(vld1q_u8(acts[i]+4+16*g));
                    for(int k=0;k<2;k++){
                        uint8x16_t code=vandq_u8(q[k],vdupq_n_u8(3));
                        int8x16_t t=vreinterpretq_s8_u8(vsubq_u8(code,vdupq_n_u8(1)));
                        dots[k][g]=vaddvq_s32(vdotq_s32(vdupq_n_s32(0),t,a));
                        q[k]=vshrq_n_u8(q[k],2);
                    }
                }
            }
            float d;
            memcpy(&d,acts[i],4);
            for(int k=0;k<2;k++)
                result[r+k]=fmaf(d,score_cpu(weights[r+k][i],dots[k]),result[r+k]);
        }
    }
    for(int r=0;r<N;r++)
        if(result[r]!=ref[r] || result[r]*gain[r]!=expected[r])return 1;
    puts("paired NEON 12/12 exact");
    return 0;
}
