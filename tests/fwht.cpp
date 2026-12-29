#include <arm_neon.h>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <type_traits>

template<typename src_t>
static bool run(const src_t *src_row,float *dst_row,int n,float scale){
    for(int once=0;once<1;once++) {
#include "../kernels/fwht.inc"
        return false;
    }
    return true;
}

int main(){
    float in[512]={},ref[512],out[512];
    unsigned short half_data[512]={};
    float scale=1.f/sqrtf(512.f);
    if(run(half_data,out,512,scale) || run(in,out,256,scale)) return 1;
    for(int k=0;k<514;k++){
        for(int j=0;j<512;j++){
            in[j]=k<512?float(j==k):std::sin(float(j))*float(j+1)*(k==512?1.f:-0.003f);
            ref[j]=in[j]*scale;
        }
        for(int len=1;len<512;len*=2) for(int i=0;i<512;i+=2*len) for(int j=i;j<i+len;j++){
            float a=ref[j],b=ref[j+len];
            ref[j]=a+b;ref[j+len]=a-b;
        }
        if(!run(in,out,512,scale) || memcmp(out,ref,sizeof out)) return 2;
    }
    puts("514 exact FWHT vectors; FP16 and 256-element inputs fall back");
}
