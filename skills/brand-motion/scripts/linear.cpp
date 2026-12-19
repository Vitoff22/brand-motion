// Linear-light compositing of premultiplied Cairo layers over a float light field.
// Input BGRA, output 16-bit RGB, linear Rec.709 (1.0 = 500 nits).
#include <algorithm>
#include <cmath>
#include <cstdint>
using namespace std;
static float eotf[256][256];
extern "C" void prime(){
    for(int a=1;a<256;a++) for(int v=0;v<=255;v++){
        float x=min(1.f,float(v)/a);
        eotf[a][v]=(x<=.04045f?x/12.92f:powf((x+.055f)/1.055f,2.4f))*a/255;
    }
}
extern "C" void compose(const uint8_t* src,uint16_t* dst,int w,int h,
                        int samples,float phase,const float* colors){
    float cx=w*(.5f-.27f*cosf(phase));
    for(int y=0;y<h;y++) for(int x=0;x<w;x++){
        float u=(x-cx)/w, v=(y-h*.35f)/w;
        float g=max(0.f,1.f-1.6f*(u*u+v*v));
        int i=y*w+x;
        float channels[3]={};
        float trans=0;
        for(int j=0;j<samples;j++){
            auto p=src+4*(i+j*w*h);
            trans+=1-p[3]/255.f;
            for(int c=0;c<3;c++) channels[c]+=eotf[p[3]][p[2-c]];
        }
        for(int c=0;c<3;c++){
            float light=colors[c]+.049f*g*g*colors[c+3];
            float val=(trans*light+channels[c])/samples;
            float nits=203*val+210*powf(max(0.f,val-.72f)/.28f,3);
            dst[3*i+c]=uint16_t(.5f+65535*clamp(nits/500,0.f,1.f));
        }
    }
}
