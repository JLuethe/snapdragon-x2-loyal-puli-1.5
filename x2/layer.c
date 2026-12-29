// Single-context diagnostic plugin. Weight and Q8_K pointers are borrowed only
// during the synchronous call. Partial results never reach the graph on failure.
#include "remote.h"
#include "pulidsp.h"
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <math.h>
#include <time.h>

static remote_handle64 handle;
static int opened, failed;
#include "matrix_shapes.h"
static const void *resident[N_MATRICES];
static const char *names[N_MATRICES]={
    "blk.0.attn_q.weight","blk.0.attn_gate.weight","blk.0.attn_output.weight",
    "blk.0.ffn_gate.weight","blk.0.ffn_up.weight","blk.0.ffn_down.weight"
};
static float staging[19968];
static double now_us(void){
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    return t.tv_sec*1e6+t.tv_nsec*.001;
}
static void finish(void){
    if(opened){
        fprintf(stderr,"layer close=%d\n",pulidsp_close(handle));
        opened=0;
    }
}
static int fallback(int rc){
    fprintf(stderr,"layer fallback rc=%d\n",rc);
    failed=1;
    finish();
    return 0;
}
int puli_layer_tile(const char *name,const void *weights,const void *acts,float *dst,int width,int rows){
    if(failed || !weights || !acts || !dst || rows<1 || rows>19968 ||
       (width!=4096 && width!=6656 && width!=19968))return 0;
    if(!opened){
        struct remote_rpc_control_unsigned_module u={.domain=CDSP_DOMAIN_ID,.enable=1};
        int rc=remote_session_control(DSPRPC_CONTROL_UNSIGNED_MODULE,&u,sizeof(u));
        if(!rc)rc=pulidsp_open(pulidsp_URI "&_dom=cdsp",&handle);
        if(rc)return fallback(rc);
        opened=1;
        atexit(finish);
    }
    int blocks=width/256, stride=blocks*70, batch=131072/stride;
    if(batch>128)batch=128;
    int calls=0;
    int id=0;
    while(id<N_MATRICES && strcmp(name,names[id]))id++;
    if(id==N_MATRICES || width!=widths[id] || rows!=heights[id])return 0;
    double start=now_us();
    {
        int32 tile[ROW_TILE];
        int sent=0;
        if(resident[id]!=weights){
            if(pulidsp_clear_matrix(handle,id))return fallback(-2);
            for(int r=0;r<rows;r+=batch){
                int n=rows-r<batch?rows-r:batch;
                int bytes=n*stride;
                if(r && getenv("PULI_FAIL_TILE"))bytes--;
                int rc=pulidsp_store_matrix(handle,id,r,(const uint8 *)weights+r*stride,bytes);
                if(rc)return fallback(rc);
                sent+=bytes;
                calls++;
            }
            resident[id]=weights;
        }
        for(int r=0;r<rows;r+=ROW_TILE){
            int n=rows-r<ROW_TILE?rows-r:ROW_TILE;
            int rc=pulidsp_multiply(handle,id,r,acts,blocks*292,tile,n);
            if(rc)return fallback(rc);
            memcpy(staging+r,tile,n*4);
            calls++;
        }
        fprintf(stderr,"resident matrix=%d weight_bytes=%d calls=%d\n",id,sent,calls);
    }
    for(int r=0;r<rows;r++)if(!isfinite(staging[r]))return fallback(-1);
    memcpy(dst,staging,rows*4);
    fprintf(stderr,"layer %s rows=%d calls=%d wall_us=%.0f\n",
            name,rows,calls,now_us()-start);
    return 1;
}
