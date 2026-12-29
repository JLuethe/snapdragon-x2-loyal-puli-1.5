// Greedy Puli prompt lookup. All proposals are verified by the actual target.
// One context, no external assistant, and no cross-request token cache.
#include "llama.h"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <stdexcept>
#include <string>
#include <vector>
using Tokens=std::vector<llama_token>;
using Clock=std::chrono::steady_clock;
static void require(bool condition,const char *why){
    if(!condition)throw std::runtime_error(why);
}
static Tokens tokenize(const llama_vocab *v,const std::string &s,bool bos){
    Tokens t(s.size()+8);
    int n=llama_tokenize(v,s.data(),s.size(),t.data(),t.size(),bos,false);
    require(n>0,"tokenization");
    t.resize(n);
    return t;
}
static bool boundary(llama_token t){
    // Puli reserves the top of its 202048-entry vocabulary for control tokens.
    return t<0 || t>=200000;
}
static Tokens propose(const Tokens &history,int limit,const Tokens &digits){
    int n=history.size();
    // Infer a single-digit progression separated by identical token spans.
    for(int step=2;step<=5 && n>=3*step;step++){
        int a=n-3*step,b=a+step,c=b+step;
        if(!std::equal(history.begin()+a+1,history.begin()+b,history.begin()+b+1) ||
           !std::equal(history.begin()+b+1,history.begin()+c,history.begin()+c+1) ||
           std::any_of(history.begin()+a,history.end(),boundary))continue;
        for(int i=0;i<7;i++){
            if(history[a]==digits[i] && history[b]==digits[i+1] && history[c]==digits[i+2]){
                Tokens next(history.begin()+c,history.end());
                next[0]=digits[i+3];
                next.resize(std::min(limit,step));
                return next;
            }
        }
    }
    // Longest repeated suffix in a bounded local window, never crossing a role marker.
    for(int k=std::min(16,n-1);k>=3;k--){
        if(std::any_of(history.end()-k,history.end(),boundary))continue;
        for(int j=n-k-1;j>=std::max(0,n-256);j--){
            if(!std::equal(history.end()-k,history.end(),history.begin()+j))continue;
            Tokens next;
            for(int i=j+k;i<n && (int)next.size()<limit && !boundary(history[i]);i++)
                next.push_back(history[i]);
            if(!next.empty())return next;
        }
    }
    return {};
}
static llama_token top(llama_context *ctx,int i){
    float *l=llama_get_logits_ith(ctx,i);
    require(l && std::all_of(l,l+202048,[](float x){return std::isfinite(x);}),"logits");
    return std::max_element(l,l+202048)-l;
}
static Tokens run(llama_context *ctx,const llama_vocab *v,Tokens history,const Tokens &digits,
                  bool speculate,bool inject){
    llama_memory_clear(llama_get_memory(ctx),true);
    require(!llama_decode(ctx,llama_batch_get_one(history.data(),history.size())),"prefill");
    Tokens result{top(ctx,-1)};
    history.push_back(result.back());
    auto start=Clock::now();
    int proposals=0,accepted=0,rollbacks=0,calls=0,cooldown=0;
    while(result.size()<10 && !llama_vocab_is_eog(v,result.back())){
        int budget=std::min(3,9-(int)result.size());
        Tokens draft;
        if(speculate && cooldown==0 && budget>0)draft=propose(history,budget,digits);
        if(cooldown)cooldown--;
        if(inject && !calls)draft={digits[0],digits[0]};
        Tokens inputs{result.back()};
        inputs.insert(inputs.end(),draft.begin(),draft.end());
        auto batch=llama_batch_get_one(inputs.data(),inputs.size());
        int8_t logits[]={1,1,1,1};
        batch.logits=logits;
        int first=(int)history.size()-1;
        require(!llama_decode(ctx,batch),"verification");
        calls++;
        proposals+=draft.size();
        for(size_t j=0;j<inputs.size();j++){
            llama_token t=top(ctx,j);
            history.push_back(t);
            result.push_back(t);
            if(j==draft.size())break;
            if(t!=draft[j]){
                require(llama_memory_seq_rm(llama_get_memory(ctx),0,first+j+1,-1),"KV rollback");
                cooldown=2;
                rollbacks++;
                break;
            }
            accepted++;
        }
    }
    printf("%s proposed=%d accepted=%d rollbacks=%d calls=%d decode_ms=%.1f\n",
           inject?"forced-miss":speculate?"lookup":"greedy",proposals,accepted,rollbacks,calls,
           std::chrono::duration<double,std::milli>(Clock::now()-start).count());
    if(inject)require(rollbacks>0,"expected rejection");
    return result;
}
int main(int argc,char **argv){
    puts("Based on Loyal Puli 1.5 by Loyal (https://loyal.ai), Q2_X2 repack");
    if(argc<2 || argc>3)return 1;
    llama_backend_init();
    auto mp=llama_model_default_params();
    mp.n_gpu_layers=0;
    auto *m=llama_model_load_from_file(argv[1],mp);
    if(!m)return 2;
    auto cp=llama_context_default_params();
    cp.n_ctx=512;
    cp.n_threads=cp.n_threads_batch=4;
    auto *ctx=llama_init_from_model(m,cp);
    if(!ctx)return 3;
    int rc=0;
    try {
        auto *v=llama_model_get_vocab(m);
        require(llama_vocab_n_tokens(v)==202048 && llama_vocab_bos(v)==200000 &&
                llama_vocab_eos(v)==200001 && llama_vocab_eot(v)==200008,"Puli vocabulary");
        Tokens digits;
        for(int i=0;i<10;i++){
            auto t=tokenize(v,std::to_string(i),false);
            require(t.size()==1,"digit token");
            digits.push_back(t.front());
        }
        if(argc==3){
            require(std::string(argv[2]).size()<=1024,"input too long");
            auto prompt=tokenize(v,argv[2],true);
            require(prompt.size()<=128,"limited to 128 input tokens");
            auto result=run(ctx,v,prompt,digits,true,false);
            char text[4096];
            int n=llama_detokenize(v,result.data(),result.size(),text,sizeof(text),true,false);
            require(n>=0,"detokenization");
            fwrite(text,1,n,stdout);
            putchar('\n');
        } else {
            int i=0;
            for(auto prompt:{"1, 2, 3, 4,","red blue green red blue green red","The capital of Australia is"}){
                printf("case %d\n",++i);
                auto t=tokenize(v,prompt,true);
                auto ref=run(ctx,v,t,digits,false,false);
                require(run(ctx,v,t,digits,true,false)==ref,"greedy drift");
                if(i==1)require(run(ctx,v,t,digits,true,true)==ref,"rollback drift");
            }
        }
    } catch(const std::exception &e){
        fprintf(stderr,"failed: %s\n",e.what());
        rc=4;
    }
    llama_free(ctx);
    llama_model_free(m);
    llama_backend_free();
    return rc;
}
