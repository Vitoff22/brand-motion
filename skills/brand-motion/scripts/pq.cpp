#include <cmath>
#include <cstdint>
#include <algorithm>
using namespace std;
static uint64_t table[16777216];
static float E[256];
static float pq[65537];
static inline double PQ(double x){
 double p=pow(x/10000.,2610./16384);
 return pow((.8359375+18.8515625*p)/(1+18.6875*p),78.84375);
}
extern "C" void init(){
 for(int i=0;i<256;++i){double x=i/255.;E[i]=pow(x,2.24)*236;}
 for(int j=0;j<=65536;++j)pq[j]=PQ(j/128.);
}
static inline uint64_t lookup(uint32_t x){
 x &= 0xffffff;
 uint64_t v=table[x];if(v)return v;
 float r=E[x>>16],g=E[(x>>8)&255],b=E[x&255];
 float peak=min({r,g,b});
 float h=clamp((peak-195.f)/41.f,0.f,1.f);
 float d=(1.0f+.8f*h*h*h)*128;
 float R=pq[int((r*.627404+g*.329282+b*.0433136)*d+.5)],G=pq[int((r*.069097+g*.91954+b*.0113612)*d+.5)],B=pq[int((r*.016392+g*.0880132+b*.895595)*d+.5)];
 float y=.2627f*R+.6780f*G+.0593f*B;
 uint64_t Y=roundf(64+876*y),U=roundf(16*(512+476.19f*(B-y))),V=roundf(16*(512+607.62f*(R-y)));
 return table[x]=Y+(U<<16)+(V<<36);
}
extern "C" void convert(uint32_t *p,uint16_t *o,int w,int h){
 int n=w*h;
 uint16_t *u=o+n,*v=u+n/4;
 for(int y=0;y<h;y+=2)for(int i=w*y;i<w*(y+1);i+=2){
  uint64_t a=lookup(p[i]),b=lookup(p[i+1]),c=lookup(p[i+w]),d=lookup(p[i+w+1]);
  o[i]=a;o[i+1]=b;o[i+w]=c;o[i+w+1]=d;
  uint64_t s=a+b+c+d+(32ull<<16)+(32ull<<36);
  *u++=(s>>22)&1023;*v++=s>>42;
 }
}
