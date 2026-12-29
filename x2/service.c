#include "pulidsp.h"
#include "qurt.h"
int x2_hvx(const unsigned char *,int,int *,int);
#include <stdlib.h>
#include <stdint.h>
#include <string.h>

#include "matrix_shapes.h"
// Each session owns one bounded layer. No pointer into a caller's QAIC buffer survives an RPC.
typedef struct { uint8 *weights; uint32 ready; } cache;
static cache *session(remote_handle64 h){return (cache *)(uintptr_t)h;}
int pulidsp_open(const char *uri, remote_handle64 *h){
    (void)uri;
    cache *c=calloc(N_MATRICES,sizeof(*c));
    if(!c)return 1;
    *h=(remote_handle64)(uintptr_t)c;
    return 0;
}
int pulidsp_clear_matrix(remote_handle64 h,uint32 id){
    if(!h || id>=N_MATRICES)return 1;
    cache *c=session(h)+id;
    free(c->weights);
    c->weights=NULL;
    c->ready=0;
    return 0;
}
int pulidsp_close(remote_handle64 h){
    if(!h)return 1;
    for(int id=0;id<N_MATRICES;id++)pulidsp_clear_matrix(h,id);
    free(session(h));
    return 0;
}
int pulidsp_store_matrix(remote_handle64 h,uint32 id,uint32 first,const uint8 *w,int bytes){
    if(!h || id>=N_MATRICES || !w || bytes<=0 || bytes>131072)return 1;
    cache *c=session(h)+id;
    const int stride=widths[id]/256*70;
    if(first!=c->ready || first>=heights[id] || bytes%stride ||
       bytes/stride>heights[id]-first)return 1;
    if(!c->weights)c->weights=malloc(heights[id]*stride);
    if(!c->weights)return 2;
    memcpy(c->weights+first*stride,w,bytes);
    c->ready+=bytes/stride;
    return 0;
}
int pulidsp_replay(remote_handle64 h,const uint8 *data,int bytes,int32 *sums,int count){
    (void)h;
    if(bytes<=0 || bytes>326*32 || bytes%326 || count!=bytes/326*17) return 1;
    if(qurt_hvx_lock(QURT_HVX_MODE_128B)!=0) return 2;
    int rc=x2_hvx(data,bytes,(int *)sums,count);
    qurt_hvx_unlock();
    return rc;
}

#include "HAP_perf.h"
int pulidsp_timed(remote_handle64 h,const uint8 *data,int bytes,int32 *sums,int count,uint32 *elapsed_us){
    uint64 start=HAP_perf_get_time_us();
    int rc=pulidsp_replay(h,data,bytes,sums,count);
    *elapsed_us=(uint32)(HAP_perf_get_time_us()-start);
    return rc;
}

int x2_project(const uint8 *,const uint8 *,int,int32 *,int);
int pulidsp_project(remote_handle64 h,const uint8 *w,int bytes,const uint8 *a,int len,
                    int32 *out,int count,uint32 *elapsed_us){
    (void)h;
    *elapsed_us=0;
    if(count<=0 || count>128 || len<=0 || len%292 || len>78*292 ||
       bytes!=count*(len/292)*70 || bytes>128*1024) return 1;
    uint64 start=HAP_perf_get_time_us();
    if(qurt_hvx_lock(QURT_HVX_MODE_128B)!=0) return 2;
    int rc=x2_project(w,a,len/292,out,count);
    qurt_hvx_unlock();
    *elapsed_us=(uint32)(HAP_perf_get_time_us()-start);
    return rc;
}

int pulidsp_multiply(remote_handle64 h,uint32 id,uint32 first,const uint8 *a,int len,int32 *rows,int count){
    if(!h || id>=N_MATRICES || !a || !rows || first>=heights[id] || count<=0 ||
       count>ROW_TILE || count>heights[id]-first)return 1;
    cache *c=session(h)+id;
    int blocks=widths[id]/256;
    if(c->ready!=heights[id] || len!=blocks*292)return 1;
    if(qurt_hvx_lock(QURT_HVX_MODE_128B)!=0)return 2;
    int rc=x2_project(c->weights+first*blocks*70,a,blocks,rows,count);
    qurt_hvx_unlock();
    return rc;
}
