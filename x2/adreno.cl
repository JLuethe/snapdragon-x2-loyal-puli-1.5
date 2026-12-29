// One work item per 256 weights. Replay uses a unit activation scale.
#pragma OPENCL FP_CONTRACT OFF
__kernel void x2_dot(__global const uchar *records, __global const float *scales,
                     __global int *sums, __global float *scores) {
    size_t row=get_global_id(0);
    __global const uchar *w=records+326*row;
    __global const char *a=(__global const char *)(w+70);
    float acc[2]={0,0};
    const float gains[4]={0.62f,0.86f,1.12f,1.48f};
    for (int j=0;j<16;j++) {
        int d=0;
        for (int k=16*j;k<16*j+16;k++) {
            int t=((w[k%64]>>(2*(k/64)))&3)-1;
            d+=t*(int)a[k];
        }
        sums[row*16+j]=d;
        acc[j/8]=fma((float)d,gains[(w[64+j/4]>>(2*(j%4)))&3],acc[j/8]);
    }
    scores[row]=fma(acc[0],scales[w[68]],acc[1]*scales[w[69]]);
}

// Each work item computes a full row in CPU accumulation order. Q8_K blocks
// are shared across rows, with a float scale followed by 256 signed bytes.
__kernel void x2_rows(__global const uchar *weights, __global const uchar *acts,
                      __global const float *scales, __global const float *gain,
                      __global float *result, int blocks) {
    size_t row=get_global_id(0);
    float total=0;
    const float gains[4]={0.62f,0.86f,1.12f,1.48f};
    for(int i=0;i<blocks;i++){
        __global const uchar *w=weights+(row*blocks+i)*70;
        __global const char *a=(__global const char *)(acts+i*292+4);
        float acc[2]={0,0};
        for(int j=0;j<16;j++){
            int dot=0;
            for(int k=j*16;k<(j+1)*16;k++){
                int t=((w[k%64]>>(2*(k/64)))&3)-1;
                dot+=t*(int)a[k];
            }
            acc[j/8]=fma((float)dot,gains[(w[64+j/4]>>(2*(j%4)))&3],acc[j/8]);
        }
        float v=fma(acc[0],scales[w[68]],acc[1]*scales[w[69]]);
        float d=as_float(vload4(0,acts+i*292));
        total=fma(d,v,total);
    }
    result[2*row]=total;
    result[2*row+1]=total*gain[row];
}
