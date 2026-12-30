// Report greedy tokens and optionally compare complete logit distributions.
#include "llama.h"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <vector>
#include <string>
#include "capture.hpp"
using Clock=std::chrono::steady_clock;
static double ms(Clock::time_point t){return std::chrono::duration<double,std::milli>(Clock::now()-t).count();}
int main(int argc,char **argv){
    if(argc<4) return 1;
    fprintf(stderr,"%s\n",strstr(argv[1],"Q2_X2")?
        "Based on Loyal Puli 1.5 by Loyal (https://loyal.ai), Q2_X2 repack":
        "Powered by Loyal Puli 1.5 by Loyal (https://loyal.ai)");
    const int steps=atoi(argv[2]);
    const bool extended=std::getenv("PULI_EXTENDED");
    if(steps<1 || steps>(extended?256:16)) return 2;
    auto start=Clock::now();
    llama_backend_init();
    auto mp=llama_model_default_params();
    mp.n_gpu_layers=0;
    auto *model=llama_model_load_from_file(argv[1],mp);
    if(!model) return 3;
    auto cp=llama_context_default_params();
    const char *capacity=std::getenv("PULI_TEST_CTX");
    cp.n_ctx=capacity?atoi(capacity):512;
    if(cp.n_ctx!=512 && cp.n_ctx!=2048 && cp.n_ctx!=4096 && cp.n_ctx!=8192) return 12;
    if(std::getenv("PULI_TEST_Q8")){
        cp.type_k=cp.type_v=GGML_TYPE_Q8_0;
        cp.flash_attn_type=LLAMA_FLASH_ATTN_TYPE_ENABLED;
    }
    Trace trace{std::getenv("PULI_TRACE")};
    if(trace.dir){cp.cb_eval=Trace::watch;cp.cb_eval_user_data=&trace;}
    const char *nt=std::getenv("PULI_TEST_THREADS");
    cp.n_threads=cp.n_threads_batch=nt?atoi(nt):4;
    if(cp.n_threads<1 || cp.n_threads>18) return 14;
    auto *ctx=llama_init_from_model(model,cp);
    if(!ctx) return 4;
    const auto *v=llama_model_get_vocab(model);
    int nv=llama_vocab_n_tokens(v);
    if(nv!=202048) return 5;
    fprintf(stderr,"load_ms=%.2f\n",ms(start));
    for(int i=3;i<argc;i++){
        llama_memory_clear(llama_get_memory(ctx),true);
        std::vector<llama_token> t(extended?4096:256);
        int n=llama_tokenize(v,argv[i],strlen(argv[i]),t.data(),t.size(),true,true);
        if(n<=0) return 6;
        if(extended && std::getenv("PULI_TEST_FILL")){
            int target=atoi(std::getenv("PULI_TEST_FILL"));
            const char *question=std::getenv("PULI_TEST_SUFFIX");
            if(!question)question=" Continue:";
            llama_token tail[128];
            int suffix=llama_tokenize(v,question,strlen(question),tail,128,false,false);
            if(target<1 || target>2048 || suffix<1 || n+suffix>target)return 15;
            const char *pad=" The trees cast long shadows along the river. Birds sing in the forest.";
            llama_token pattern[64];
            int len=llama_tokenize(v,pad,strlen(pad),pattern,64,false,false);
            if(len<1)return 16;
            for(int k=0;n<target-suffix;k++)t[n++]=pattern[k%len];
            std::copy_n(tail,suffix,t.begin()+n);
            n+=suffix;
        }
        if(n+steps>int(cp.n_ctx))return 17;
        const int prompt=n;
        std::string text;
        auto first=Clock::now(),decode=first;
        double prefill=0;
        for(int j=0;j<steps;j++){
            if(!j && std::getenv("PULI_SEQUENTIAL")){
                for(int k=0;k<n;k++)
                    if(llama_decode(ctx,llama_batch_get_one(t.data()+k,1))) return 7;
            } else {
                int chunk=std::min(128,(int)llama_n_batch(ctx));
                if(chunk<=0)return 18;
                for(int k=0;k<n;k+=chunk)
                    if(llama_decode(ctx,llama_batch_get_one(t.data()+k,std::min(chunk,n-k))))return 7;
            }
            auto *p=llama_get_logits_ith(ctx,-1);
            if(!p || !std::all_of(p,p+nv,[](float x){return std::isfinite(x);})) return 8;
            t[0]=std::max_element(p,p+nv)-p;
            if(!j){
                prefill=ms(first);
                fprintf(stderr,"first_ms=%.2f\n",ms(start));
                decode=Clock::now();
            }
            char piece[1024];
            int len=llama_token_to_piece(v,t[0],piece,sizeof piece,0,true);
            if(len<0) return 9;
            text.append(piece,len);
            n=1;
            if(fwrite(p,sizeof(float),nv,stdout)!=(size_t)nv) return 10;
            fprintf(stderr,"id %d\n",t[0]);
        }
        fprintf(stderr,"answer=");
        for(unsigned char c:text)fprintf(stderr,"%02x",(unsigned)c);
        fprintf(stderr,"\n");
        fprintf(stderr,"sample=%d prompt=%d prefill_ms=%.2f remaining_steps=%d remaining_ms=%.2f text=%s\n",
                i-3,prompt,prefill,steps-1,ms(decode),text.c_str());
    }
    fprintf(stderr,"total_ms=%.2f\n",ms(start));
    llama_free(ctx);
    llama_model_free(model);
    llama_backend_free();
    if(trace.dir && !trace.done) return 11;
}
