// Optional first-token FFN gate trace. Keep activation buffers local.
#include "ggml.h"
struct Trace {
    const char *dir=nullptr;
    bool done=false;
    static bool named(ggml_tensor *t,const char *name){return t && !strcmp(t->name,name);}
    void save(const char *key,ggml_tensor *t,int length){
        if(!t || t->type!=GGML_TYPE_F32 || t->nb[0]!=4 || !t->data || ggml_nelements(t)<length){
            fprintf(stderr,"bad tensor for %s\n",key);std::exit(13);
        }
        auto path=std::string(dir)+"/"+key+".f32";
        if(std::getenv("PULI_LAYER") && !done) path+=".cold";
        FILE *file=fopen(path.c_str(),"wb");
        if(!file || fwrite(t->data,4,length,file)!=(size_t)length || fclose(file)) std::exit(14);
    }
    static bool watch(ggml_tensor *t,bool ask,void *ptr){
        auto &self=*static_cast<Trace*>(ptr);
        if(std::getenv("PULI_LAYER")){
            bool selected=named(t,"l_out-0");
            if(ask)return ggml_nrows(t)==1 && (selected || (t->op==GGML_OP_MUL_MAT && t->src[0] &&
                !strncmp(t->src[0]->name,"blk.0.",6) && (int)t->src[0]->type==145));
            if(selected){
                self.save("layer",t,6656);
                self.done=true;
            } else {
                self.save(t->src[0]->name,t,t->ne[0]);
                const auto key=std::string(t->src[0]->name)+".input";
                self.save(key.c_str(),t->src[1],t->src[1]->ne[0]);
            }
            return true;
        }
        if(self.done) return !ask;
        auto *a=t->src[0],*b=t->src[1];
        const bool scale=t->op==GGML_OP_MUL && named(b,"blk.0.ffn_gate.in_scale");
        const bool dot=t->op==GGML_OP_MUL_MAT && named(a,"blk.0.ffn_gate.weight");
        const bool out=t->op==GGML_OP_MUL && named(b,"blk.0.ffn_gate.out_scale");
        if(ask) return scale || dot || out;
        if(scale){
            self.save("input",a,6656);
            self.save("scaled",t,6656);
        }
        if(dot){
            self.save("rotated",b,6656);
            self.save("projection",t,19968);
        }
        if(out){
            self.save("output",t,19968);
            self.done=true;
        }
        return true;
    }
};
