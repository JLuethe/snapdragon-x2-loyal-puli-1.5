#include "chat.h"
#include "gguf.h"
#include <set>
#include <cstdio>
int main(int argc,char **argv) try {
    if(argc!=2) return 1;
    puts("Powered by Loyal Puli 1.5 by Loyal (https://loyal.ai), metadata-only tests");
    auto *g=gguf_init_from_file(argv[1],{true,nullptr});
    if(!g) return 2;
    auto key=gguf_find_key(g,"tokenizer.chat_template");
    if(key<0) return 3;
    auto t=common_chat_templates_init(nullptr,gguf_get_val_str(g,key));
    gguf_free(g);
    common_chat_templates_inputs in;
    in.messages.push_back({"user","What is the weather in Lima?"});
    std::set<std::string> prompts;
    int strengths[]={8,32,256,512},idx=0;
    for(auto effort:{"low","medium","high","xhigh"}){
        in.chat_template_kwargs["reasoning_effort"]=std::string("\"")+effort+"\"";
        auto s=common_chat_templates_apply(t.get(),in).prompt.str();
        if(s.find("Lima")==std::string::npos || s.find("Reasoning strength: "+std::to_string(strengths[idx++])+".")==std::string::npos) return 4;
        prompts.insert(s);
    }
    if(prompts.size()!=4) return 5;
    puts("Four distinct reasoning prompts");
    in.tools.push_back({"weather","Return local weather",R"({"type":"object","properties":{"city":{"type":"string"}},"required":["city"]})"});
    auto initial=common_chat_templates_apply(t.get(),in).prompt.str();
    if(initial.find("weather")==std::string::npos || initial.find("city")==std::string::npos) return 6;
    common_chat_msg call;
    call.role="assistant";
    call.tool_calls.push_back({"weather",R"({"city":"Lima"})","call_1"});
    in.messages.push_back(call);
    common_chat_msg reply;
    reply.role="tool";reply.tool_name="weather";reply.tool_call_id="call_1";
    reply.content="test-weather-19C";
    in.messages.push_back(reply);
    in.messages.push_back({"assistant","It is 19C."});
    in.messages.push_back({"user","Repeat in Fahrenheit."});
    auto final=common_chat_templates_apply(t.get(),in).prompt.str();
    for(auto word:{"Lima","test-weather-19C","It is 19C.","Fahrenheit"})
        if(final.find(word)==std::string::npos) return 7;
    puts("Mock tool argument, result and multi-turn continuation rendered");
    return 0;
} catch(const std::exception &e) {
    fprintf(stderr,"%s\n",e.what()); return 8;
}
