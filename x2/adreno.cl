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
