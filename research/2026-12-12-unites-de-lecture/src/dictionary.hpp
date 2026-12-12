#pragma once
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <vector>

namespace reading {
using std::size_t;
using S=std::string;
using Lex=std::unordered_set<S>;
using Val=std::array<S,8>;
using Code=std::uint64_t;
using Freq=std::uint64_t;
using Patterns=std::vector<std::vector<int>>;
using std::vector;
using std::map;
using std::pair;
using std::set;
using std::tuple;

struct Dictionary {
    S letters;
    vector<S> words;
    vector<S> labels;
    Patterns tests;
    Lex lex;
    int rev=-1;
    explicit Dictionary(const char *path){
        std::ifstream in(path);
        int n=0;
        in>>letters>>n;
        if(letters!="qokteEdy" || n<=0 || n>63)throw std::runtime_error("Unexpected alphabet");
        for(int i=0;i<n;i++){
            S s;in>>s;
            labels.push_back(s);
            tests.emplace_back();
            for(char c:s){
                auto j=letters.find(c);
                if(j==S::npos)throw std::runtime_error("Unknown unit");
                tests.back().push_back(int(j));
            }
        }
        size_t nw=0;
        in>>nw;
        words.resize(nw);
        for(auto &s:words){
            if(!(in>>s)||s.empty())throw std::runtime_error("Dictionary incomplete");
        }
        if(!std::is_sorted(words.begin(),words.end())||
           std::adjacent_find(words.begin(),words.end())!=words.end())
            throw std::runtime_error("Expect strictly sorted word types");
    }
    void orient(int way){
        rev=way;
        lex.clear();lex.reserve(words.size()*2);
        for(auto s:words){
            if(rev)std::reverse(s.begin(),s.end());
            lex.insert(std::move(s));
        }
    }
    bool found(const S &s)const{return lex.find(s)!=lex.end();}
    bool fits(const Val&v,int j)const{
        S s;
        for(int i:tests[j])s+=v[i];
        return found(s);
    }
    Code missing(const Val &v,int start,int end)const{
        Code mask=0;
        for(int j=start;j<end;j++)if(!fits(v,j)) mask|=Code(1)<<j;
        return mask;
    }
};
inline S id(const Val&v){
    S name;
    for(auto &s:v){if(!name.empty())name+=".";name+=s.empty()?"-":s;}
    return name;
}
inline int pop(Code a){return __builtin_popcountll(a);}
inline int sign_tag(const Val &v){
    // Bits indicate a merger of the two bars or loops, and a literal double loop.
    return int(v[2]==v[3])+2*int(v[4]==v[5])+4*int(v[4]+v[4]==v[5]);
}
struct Group {
    Freq count=0;
    S example;
    void add(const Val &v){
        if(!count)example=id(v);
        ++count;
    }
};
using Histogram=map<pair<int,Code>,Group>;
inline void write(std::ostream &out,const Histogram &hist,int rev){
    for(const auto &r:hist)
        out<<rev<<","<<r.first.first<<","<<r.first.second<<","<<r.second.count<<","<<r.second.example<<"\n";
}
}
