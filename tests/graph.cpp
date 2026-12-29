#include "ggml.h"
#include "ggml-cpu.h"
#include "gguf.h"
#include <cstdio>
#include <cmath>
#include <cstring>
#include <random>
extern "C" int x2_repack(const unsigned char *, unsigned char *, size_t);

int main(int argc,char **argv) {
    if(argc==2) {
        puts("Based on Loyal Puli 1.5 by Loyal (https://loyal.ai), Q2_X2 header validation");
        auto *h=gguf_init_from_file(argv[1],{true,nullptr});
        if (!h) return 3;
        int count=0;
        for(int64_t i=0;i<gguf_get_n_tensors(h);i++)
            if(gguf_get_tensor_type(h,i)==GGML_TYPE_Q2_X2) count++;
        gguf_free(h);
        printf("Q2_X2 tensors in GGUF: %d\n",count);
        if(count!=312) return 4;
    }
    std::mt19937 rng(145);
    int checked=0;
    for(int n:{4096,6656,19968}) for(int batch:{1,3,8}) {
        auto *ctx=ggml_init({32*1024*1024,nullptr,false});
        auto *orig=ggml_new_tensor_2d(ctx,GGML_TYPE_TQ1_G,n,8);
        auto *x2=ggml_new_tensor_2d(ctx,GGML_TYPE_Q2_X2,n,8);
        auto *a=ggml_new_tensor_2d(ctx,GGML_TYPE_F32,n,batch);
        auto *w=(unsigned char*)orig->data;
        for(size_t i=0;i<ggml_nbytes(orig);i++) w[i]=rng()%256;
        if(x2_repack(w,(unsigned char*)x2->data,n*8/256)) return 1;
        for(int i=0;i<n*batch;i++) ((float*)a->data)[i]=((int)(rng()%2001)-1000)/1000.f;
        auto *graph=ggml_new_graph(ctx);
        auto *idx=ggml_new_tensor_1d(ctx,GGML_TYPE_I32,3);
        const int indices[]={7,0,3};
        memcpy(idx->data,indices,sizeof indices);
        auto *rows=ggml_get_rows(ctx,x2,idx);
        auto *refrows=ggml_get_rows(ctx,orig,idx);
        ggml_build_forward_expand(graph,rows);
        ggml_build_forward_expand(graph,refrows);
        auto *ref=ggml_mul_mat(ctx,orig,a);
        auto *out=ggml_mul_mat(ctx,x2,a);
        ggml_build_forward_expand(graph,ref);
        ggml_build_forward_expand(graph,out);
        if(ggml_graph_compute_with_ctx(ctx,graph,1)!=GGML_STATUS_SUCCESS) return 2;
        if(memcmp(rows->data,refrows->data,ggml_nbytes(rows))) return 6;
        for(int i=0;i<8*batch;i++){
            auto x=((float*)ref->data)[i], y=((float*)out->data)[i];
            if(!std::isfinite(x)||x!=y){fprintf(stderr,"width %d batch %d index %d: %g != %g\n",n,batch,i,x,y);return 5;}
            checked++;
        }
        ggml_free(ctx);
    }
    printf("%d exact matmul outputs and 27 exact gathered rows across 9 graphs\n",checked);
}
