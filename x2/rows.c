// Compare complete rows with the CPU trace. All memory is passed through QAIC.
#include "remote.h"
#include "pulidsp.h"
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <stdint.h>
enum { N=12, B=26 };
static unsigned char acts[B][292],weights[N][B][70],records[N][B][326];
static float gain[N],ref[N],expected[N];
static int32_t replies[N*B][17];
extern void ggml_vec_dot_q2_x2_q8_K(int,float *,size_t,const void *,size_t,const void *,size_t,int);
static double now(void){
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    return t.tv_sec*1e6+t.tv_nsec*1e-3;
}
extern const float tq1_g_gain_cpu[4],tq1_g_scale_cpu[256];
// Preserve the CPU reference's fused multiply-add order on the returned group sums.
static float score_cpu(const unsigned char *w,const int32_t *s) {
    float a[2]={0,0};
    for(int j=0;j<16;j++) {
        int g=(w[64+j/4]>>(2*(j%4)))&3;
        a[j/8]=fmaf(tq1_g_gain_cpu[g],(float)s[j],a[j/8]);
    }
    return fmaf(a[0],tq1_g_scale_cpu[w[68]],a[1]*tq1_g_scale_cpu[w[69]]);
}
#include "pair.h"
static int replay(remote_handle64 h,int chunk,int dsp_rows){
    float stitched[N];
    int requests=0;
    uint32 dsp_us=0,elapsed=0;
    double start=now();
    for(int i=0;i<dsp_rows*B;i+=chunk){
        int n=dsp_rows*B-i;
        if(n>chunk)n=chunk;
        int rc=pulidsp_timed(h,(const unsigned char *)records+i*326,n*326,
                              (int32 *)replies[i],n*17,&elapsed);
        dsp_us+=elapsed;
        if(rc){fprintf(stderr,"replay failure %x\n",rc);return 1;}
        requests++;
    }
    double stop=now();
    int exact=0;
    float maxerr=0, device_error=0; int device_exact=0;
    for(int r=0;r<N;r++){
        float dot=0,device_dot=0;
        if(r<dsp_rows){
            for(int j=0;j<B;j++){
                float scale,v;
                memcpy(&scale,acts[j],4);
                memcpy(&v,&replies[r*B+j][16],4);
                if(!isfinite(v))return 3;
                device_dot=fmaf(scale,v,device_dot);
                dot=fmaf(scale,score_cpu(weights[r][j],replies[r*B+j]),dot);
            }
            device_exact+=device_dot==ref[r] && device_dot*gain[r]==expected[r];
            device_error=fmaxf(device_error,fmaxf(fabsf(device_dot-ref[r]),fabsf(device_dot*gain[r]-expected[r])));
        } else {
            ggml_vec_dot_q2_x2_q8_K(6656,&dot,0,weights[r],0,acts,0,1);
        }
        stitched[r]=dot*gain[r];
        if(!isfinite(dot)||!isfinite(stitched[r]))return 2;
        if(dot==ref[r] && stitched[r]==expected[r])exact++;
        maxerr=fmaxf(maxerr,fmaxf(fabsf(dot-ref[r]),fabsf(stitched[r]-expected[r])));
    }
    printf("rows DSP %d CPU %d chunk %d calls %d rpc_us %.1f exact %d/%d max_abs %.9g\n",
           dsp_rows,N-dsp_rows,chunk,requests,stop-start,exact,N,maxerr);
    if(dsp_rows) printf("service_us %u host_and_transport_us %.1f\n",dsp_us,stop-start-dsp_us);
    if(dsp_rows) printf("device scaling exact %d/%d max_abs %.9g\n",device_exact,dsp_rows,device_error);
    return exact!=N || device_exact!=dsp_rows;
}
int main(void){
    puts("Based on Loyal Puli 1.5 by Loyal (https://loyal.ai), Q2_X2 row replay");
    FILE *f=fopen("build/x2hex/rows.bin","rb");
    if(!f)return 1;
#define READ(a) if(fread(a,1,sizeof(a),f)!=sizeof(a))return 1
    READ(acts);READ(weights);READ(gain);READ(ref);READ(expected);
    fclose(f);
    if(paired())return 5;
    double t=now();
    for(int r=0;r<N;r++) for(int j=0;j<B;j++){
        memcpy(records[r][j],weights[r][j],70);
        memcpy(records[r][j]+70,acts[j]+4,256);
    }
    printf("host pack_us %.1f\n",now()-t);
    remote_handle64 h;
    struct remote_rpc_control_unsigned_module u={.domain=CDSP_DOMAIN_ID,.enable=1};
    int rc=remote_session_control(DSPRPC_CONTROL_UNSIGNED_MODULE,&u,sizeof(u));
    if(!rc)rc=pulidsp_open(pulidsp_URI "&_dom=cdsp",&h);
    if(rc){fprintf(stderr,"open failed %x\n",rc);return 1;}
    // Reject an incomplete block, close immediately and reopen for valid data.
    int invalid=pulidsp_replay(h,records[0][0],325,(int32 *)replies[0],17);
    int closed=pulidsp_close(h);
    if(!invalid || closed || pulidsp_open(pulidsp_URI "&_dom=cdsp",&h))return 4;
    puts("short request rejected, session closed and reopened");
    // A partially populated resident matrix must not be executable. Reject
    // duplicate, misaligned and out-of-order writes, then allow a clean reset.
    int32 probe;
    int bad=pulidsp_store_matrix(h,0,0,weights[0][0],B*70) ||
        !pulidsp_multiply(h,0,0,acts[0],sizeof acts,&probe,1) ||
        !pulidsp_store_matrix(h,0,0,weights[0][0],B*70) ||
        !pulidsp_store_matrix(h,0,1,weights[0][0],B*70-1) ||
        !pulidsp_store_matrix(h,0,2,weights[0][0],B*70) ||
        !pulidsp_store_matrix(h,6,0,weights[0][0],B*70) ||
        pulidsp_clear_matrix(h,0) || pulidsp_clear_matrix(h,0) ||
        pulidsp_store_matrix(h,0,0,weights[0][0],B*70);
    int early=pulidsp_close(h);
    if(bad || early || pulidsp_open(pulidsp_URI "&_dom=cdsp",&h))return 5;
    if(!pulidsp_store_matrix(h,0,1,weights[0][0],B*70)){
        pulidsp_close(h);
        return 6;
    }
    puts("cache rejection, reset and early close passed");
    // Same fixture as the legacy calls. Pass the activation vector once.
    int32 tile[N];
    uint32 service=0;
    double start=now();
    rc=pulidsp_project(h,weights[0][0],sizeof weights,acts[0],sizeof acts,
                       tile,N,&service);
    double elapsed=now()-start;
    if(!rc && memcmp(tile,ref,sizeof ref))rc=6;
    if(!rc)printf("project rows=12 calls=1 service_us=%u wall_us=%.1f exact=12/12\n",service,elapsed);
    rc=rc||replay(h,B,0)||replay(h,B,12)||replay(h,32,12)||replay(h,B,6);
    int close_rc=pulidsp_close(h);
    return rc||close_rc;
}
