#include <stdint.h>
#include <string.h>
#include <hexagon_types.h>
#include <hexagon_protos.h>
typedef unsigned char vec __attribute__((ext_vector_type(128)));

// A single 128-byte activation load yields eight independently weighted groups.
static void half_dot(vec trit,const unsigned char *a,int *out){
    HVX_Vector x;
    memcpy(&x,a,128);
    HVX_Vector p=Q6_Vw_vrmpy_VbVb((HVX_Vector)trit,x);
    p=Q6_Vw_vadd_VwVw(p,Q6_V_vror_VR(p,4));
    p=Q6_Vw_vadd_VwVw(p,Q6_V_vror_VR(p,8));
    int partial[32] __attribute__((aligned(128)));
    memcpy(partial,&p,128);
    for(int j=0;j<8;j++) out[j]=partial[4*j];
}

int x2_hvx(const unsigned char *records,int bytes,int *out,int count){
    if(!records || !out || bytes<=0 || bytes%326 || count!=bytes/326*17) return 1;
    const float gain[4]={0.62f,0.86f,1.12f,1.48f};
    extern const float scale_table[256];
    for(; bytes; bytes-=326,records+=326,out+=17){
        vec packed;
        memcpy(&packed,records,64);
        memcpy((unsigned char *)&packed+64,records,64);
        vec shift={0};
        memset((unsigned char *)&shift+64,2,64);
        vec planes=packed>>shift;
        half_dot((planes&3)-1,records+70,out);
        half_dot(((planes>>4)&3)-1,records+198,out+8);
        float partial[2]={0,0};
        for(int j=0;j<16;j++){
            int gi=(records[64+j/4]>>(2*(j%4)))&3;
            partial[j/8]=__builtin_fmaf(gain[gi],(float)out[j],partial[j/8]);
        }
        float score=__builtin_fmaf(partial[0],scale_table[records[68]],partial[1]*scale_table[records[69]]);
        memcpy(out+16,&score,4);
    }
    return 0;
}
