#include "llama.h"
#include <algorithm>
#include <cstdio>
#include <cmath>
#include <vector>
#include <cstring>

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    fprintf(stderr, "Powered by Loyal Puli 1.5 by Loyal (https://loyal.ai)\n");
    llama_backend_init();
    auto mp = llama_model_default_params();
    mp.n_gpu_layers = 0;
    auto *m = llama_model_load_from_file(argv[1],mp);
    if (!m) return 3;
    auto cp = llama_context_default_params();
    cp.n_ctx = 512;
    cp.n_threads = cp.n_threads_batch = 12;
    auto *ctx = llama_init_from_model(m,cp);
    if (!ctx) return 4;
    auto *v = llama_model_get_vocab(m);
    int nv = llama_vocab_n_tokens(v);
    std::vector<llama_token> t(256);
    int n = llama_tokenize(v,argv[2],strlen(argv[2]),t.data(),t.size(),true,true);
    if (n <= 0) return 5;
    for (int step=0;step<16;step++) {
        if (llama_decode(ctx,llama_batch_get_one(t.data(),n))) return 6;
        auto *p = llama_get_logits_ith(ctx,-1);
        if (!p || !std::all_of(p,p+nv,[](float x){ return std::isfinite(x); })) return 7;
        t[0] = std::max_element(p,p+nv)-p;
        n = 1;
        if (fwrite(p,sizeof(float),nv,stdout)!=(size_t)nv) return 8;
        fprintf(stderr,"token %d = %d\n",step,t[0]);
    }
    llama_free(ctx);
    llama_model_free(m);
    llama_backend_free();
}
