"""Build the Kestrel F43 glTF 2.0 model. Run with Python 3 and NumPy."""
import json
import math
import struct
import sys
from pathlib import Path
import numpy as np


class Model:
    def __init__(self):
        self.nodes, self.meshes, self.materials = [], [], []
        self.views, self.accessors, self.data = [], [], bytearray()

    def node(self, name, parent=None, **fields):
        index = len(self.nodes)
        self.nodes.append(dict(name=name, **fields))
        if parent is not None:
            self.nodes[parent].setdefault("children", []).append(index)
        return index

    def material(self, name, rgb, metal=0.0, rough=0.45):
        color = [(int(rgb[i:i+2], 16) / 255) for i in (0, 2, 4)]
        linear = [c/12.92 if c <= 0.04045 else ((c+0.055)/1.055)**2.4 for c in color]
        self.materials.append(dict(name=name, doubleSided=True, pbrMetallicRoughness=dict(
            baseColorFactor=linear+[1], metallicFactor=metal, roughnessFactor=rough)))
        return len(self.materials)-1

    def accessor(self, values, dtype, kind, bounds=False):
        a = np.asarray(values, dtype=dtype)
        self.data.extend(bytes((-len(self.data)) % 4))
        self.views.append(dict(buffer=0, byteOffset=len(self.data), byteLength=a.nbytes))
        self.data.extend(a.tobytes())
        acc = dict(bufferView=len(self.views)-1, componentType=5126 if dtype=="<f4" else 5123,
                   count=len(a), type=kind)
        if bounds:
            acc.update(min=a.min(axis=0).tolist(), max=a.max(axis=0).tolist())
        self.accessors.append(acc)
        return len(self.accessors)-1

    def surface(self, name, rings, material, parent, cap=True, loop=False):
        rings = np.asarray(rings, dtype=float)
        count, sides, _ = rings.shape
        pts = rings.reshape(-1,3).tolist()
        faces = []
        for i in range(count if loop else count-1):
            k=(i+1)%count
            for j in range(sides):
                l=(j+1)%sides
                a,b,c,d=i*sides+j,i*sides+l,k*sides+l,k*sides+j
                outward = (rings[i,j]+rings[i,l])/2-rings[i].mean(axis=0)
                if np.dot(np.cross(np.subtract(pts[b],pts[a]),np.subtract(pts[c],pts[a])),outward)<0:
                    faces.extend(((a,c,b),(a,d,c)))
                else:
                    faces.extend(((a,b,c),(a,c,d)))
        if cap and not loop:
            for i,k in ((0,1),(count-1,count-2)):
                start=len(pts)
                pts.extend(rings[i].tolist())
                center=len(pts)
                pts.append(rings[i].mean(axis=0).tolist())
                outward=rings[i].mean(axis=0)-rings[k].mean(axis=0)
                for j in range(sides):
                    a,b=start+j,start+(j+1)%sides
                    if np.dot(np.cross(np.subtract(pts[a],pts[center]),np.subtract(pts[b],pts[center])),outward)<0: a,b=b,a
                    faces.append((center,a,b))
        self.mesh(name,pts,faces,material,parent)

    def mesh(self,name,points,faces,material,parent):
        p=np.asarray(points); f=np.asarray(faces)
        normals=np.zeros(p.shape)
        fn=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
        for j in range(3): np.add.at(normals,f[:,j],fn)
        lengths=np.linalg.norm(normals,axis=1)
        # Flat annular end faces lie in the hub plane. At a coincident seam
        # the area-weighted fan can cancel; use its outward axial normal.
        for i in np.flatnonzero(lengths<1e-10):
            axis=int(np.argmax(np.abs(p[i]-p.mean(axis=0)))) if not name.endswith("_TYRE") else 0
            normals[i]=np.eye(3)[axis]*(1 if p[i,axis]>=p[:,axis].mean() else -1)
        normals/=np.linalg.norm(normals,axis=1,keepdims=True)
        # Provide a continuous UV coordinate for shaders that require TEXCOORD_0.
        uv=p[:,[2,1]]-p[:,[2,1]].min(axis=0)
        uv/=np.maximum(1e-9,uv.max(axis=0))
        attributes=dict(POSITION=self.accessor(p,"<f4","VEC3",True),
                        NORMAL=self.accessor(normals,"<f4","VEC3"), TEXCOORD_0=self.accessor(uv,"<f4","VEC2"))
        self.meshes.append(dict(name=name, primitives=[dict(attributes=attributes,indices=self.accessor(f.ravel(),"<u2","SCALAR"),material=material)]))
        self.node(name,parent,mesh=len(self.meshes)-1)

    def write(self,path):
        self.data.extend(bytes((-len(self.data))%4))
        doc=dict(asset=dict(version="2.0",generator="Kestrel F43 parametric modeller"),
                 scenes=[dict(nodes=[0])],scene=0,nodes=self.nodes,meshes=self.meshes,
                 materials=self.materials,accessors=self.accessors,bufferViews=self.views,buffers=[dict(byteLength=len(self.data))])
        header=json.dumps(doc,separators=(",",":")).encode()
        header+=b" "*((-len(header))%4)
        length=28+len(header)+len(self.data)
        path.write_bytes(struct.pack("<4sII",b"glTF",2,length)+struct.pack("<I4s",len(header),b"JSON")+header+
                         struct.pack("<I4s",len(self.data),b"BIN\x00")+self.data)


def build():
    m=Model()
    ember=m.material("Ember orange clearcoat","E15723",.26,.25)
    pearl=m.material("Warm ivory","FFEFCA",.12,.31)
    mint=m.material("Glacier mint","72E7C8",.15,.3)
    black=m.material("Graphite composite","232A31",.31,.36)
    dark=m.material("Cockpit carbon","11191F",.10,.53)
    rubber=m.material("Slick rubber","292B2E",.02,.81)
    rim=m.material("Titanium graphite","525962",.72,.30)
    alu=m.material("Brushed aluminium","B4BEC4",.76,.28)
    red=m.material("Rear warning lamp","FF3227",.08,.23)
    visor=m.material("Smoked blue visor","203D4F",.6,.13)
    root=m.node("CAR"); body=m.node("BODY",root)
    tau=2*math.pi
    def loft(name, sections, mat, parent=body, exponent=.72, n=24):
        # Each cross-section is (z, centre x, bottom, top, half-width).
        rings=[]
        for z,x,b,t,w in sections:
            ring=[]
            for a in np.arange(n)*tau/n:
                c,s=math.cos(a),math.sin(a)
                ring.append([x+w*math.copysign(abs(c)**exponent,c),(t+b)/2+(t-b)/2*math.copysign(abs(s)**exponent,s),z])
            rings.append(ring)
        m.surface(name,rings,mat,parent)
    def tube(name,centres,r,mat,parent=body,n=10):
        rings=[]; pts=np.array(centres,dtype=float)
        if name.startswith("Halo") and len(pts)>2:
            guides=np.vstack([pts[0],pts,pts[-1]])
            curve=[]
            for j in range(len(pts)-1):
                a,b,c,d=guides[j:j+4]
                for t in (0,.25,.5,.75):
                    curve.append(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
            pts=np.array([*curve,pts[-1]])
        for i,p in enumerate(pts):
            direction=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]
            direction/=np.linalg.norm(direction)
            ref=[0,1,0] if abs(direction[1])<.85 else [0,0,1]
            u=np.cross(direction,ref); u/=np.linalg.norm(u); v=np.cross(direction,u)
            rings.append([p+r*(math.cos(a)*u+math.sin(a)*v) for a in np.arange(n)*tau/n])
        m.surface(name,rings,mat,parent)
    def plate(name, profile,axis,lo,hi,mat,parent=body):
        rings=[]
        for d in [lo,hi]:
            rings.append([[d,y,z] if axis=="x" else [y,d,z] for y,z in profile])
        m.surface(name,rings,mat,parent)
    def foil(name,sections,mat):
        # Span stations define leading edge, chord and camber for a swept foil.
        rings=[]
        for x,y,z,chord,rise in sections:
            rings.append([[x,y+dy,z-chord*t] for t,dy in
                          [(0,0),(.10,.017),(.35,.022+rise*.12),(.7,.014+rise*.55),(1,rise),(.99,rise-.009),(.65,rise*.38-.012),(.15,-.012)]])
        m.surface(name,rings,mat,body)
    def wheel_surface(name,profile,mat,parent,n=64,cap=True):
        rings=[[[x,r*math.cos(a),r*math.sin(a)] for a in np.arange(n)*tau/n] for x,r in profile]
        m.surface(name,rings,mat,parent,cap=cap)
    # Monocoque, raised nose, recessed seat and tapering engine cover.
    loft("Carbon survival cell",[(2.56,0,.225,.265,.028),(2.44,0,.22,.31,.094),(1.86,0,.24,.40,.145),(1.27,0,.19,.48,.236),(.87,0,.135,.50,.281),(.52,0,.11,.40,.309),(-.58,0,.11,.38,.307),(-1.05,0,.13,.50,.25),(-2.02,0,.17,.32,.12)],black)
    nose=[(2.60,0,.259,.286,.024),(2.55,0,.247,.317,.068),(2.31,0,.254,.358,.109),(1.90,0,.29,.425,.144),(1.34,0,.318,.526,.213),(.87,0,.347,.59,.28),(.63,0,.367,.612,.308),(.45,0,.367,.576,.303)]
    loft("Painted needle nose",nose,ember)
    loft("Ivory nose flash",[(z,0,t-.006,t+.002,min(.046,w*.31)) for z,x,b,t,w in nose],pearl,exponent=.53)
    loft("Seat and cockpit well",[(.47,0,.26,.39,.235),(.29,0,.25,.355,.236),(-.33,0,.25,.345,.222),(-.54,0,.28,.6,.201),(-.62,0,.30,.65,.158)],dark)
    for s in [-1,1]:
        loft("Cockpit sill",[(.60,s*.245,.36,.58,.058),(.27,s*.278,.35,.57,.054),(-.27,s*.27,.32,.565,.068),(-.62,s*.215,.36,.67,.087)],ember)
    loft("Spine and engine fairing",[(-.54,0,.32,.57,.245),(-.68,0,.28,.826,.30),(-.90,0,.23,.895,.316),(-1.14,0,.21,.84,.27),(-1.41,0,.185,.68,.222),(-1.84,0,.16,.497,.141),(-2.16,0,.157,.374,.105)],ember)
    plate("Dorsal fin",[(.837,-.87),(.891,-.94),(.67,-1.63),(.51,-1.93),(.48,-1.81),(.63,-1.37)],"x",-.012,.012,pearl)
    loft("Airbox intake rim",[(-.66,0,.695,.966,.124),(-.79,0,.66,.965,.135),(-1.04,0,.58,.86,.10)],black,exponent=.84)
    loft("Airbox intake throat",[(-.651,0,.738,.926,.092),(-.663,0,.737,.926,.092)],dark)
    # A separate undercut and two-colour shoulder give the pods a stepped profile.
    for s in [-1,1]:
        pod=[(.53,.497,.27,.49,.145),(.43,.519,.248,.56,.207),(.27,.532,.207,.609,.248),(-.08,.537,.20,.606,.271),(-.42,.515,.179,.56,.268),(-.82,.47,.163,.476,.241),(-1.18,.392,.148,.373,.194),(-1.55,.286,.139,.27,.137),(-1.77,.238,.139,.208,.077)]
        loft("Sculpted sidepod",[(z,s*x,b,t,w) for z,x,b,t,w in pod],ember,exponent=.61)
        loft("Recessed radiator inlet",[(.545,s*.496,.307,.466,.122),(.529,s*.496,.307,.466,.125)],dark,exponent=.53)
        for i in range(4):
            x=s*(.422+i*.046)
            tube("Intake divider",[(x,.31,.549),(x+s*.013,.46,.549)],.0042,black)
        stripe=[(z,s*(x+w*.96), b+(t-b)*.55, b+(t-b)*.67,.013) for z,x,b,t,w in pod[1:]]
        loft("Mint flank pinstripe",stripe,mint,exponent=.55,n=12)
        floor=[(.205,1.30),(.30,.83),(.66,.69),(.842,.42),(.862,-.30),(.833,-1.17),(.693,-1.60),(.45,-2.03),(.15,-2.18),(.10,-.65)]
        plate("Venturi floor",[(s*x,z) for x,z in floor],"y",.054,.093,black)
        tube("Floor rim",[(s*.844,.10,.40),(s*.865,.101,-.30),(s*.832,.113,-1.13)],.009,mint)
        for i in range(5):
            z=-.20-i*.101
            tube("Cooling louvre",[(s*.39,.605-i*.012,z),(s*.51,.608-i*.013,z-.050),(s*.63,.595-i*.016,z-.072)],.009,black)
    # Halo follows a horseshoe around the helmet and joins at the front pylon.
    for s in [-1,1]:
        tube("Halo arc",[(s*.245,.61,-.47),(s*.291,.803,-.30),(s*.282,.847,-.07),(s*.228,.841,.136),(s*.14,.82,.282),(0,.803,.363)],.0275,black,n=16)
        tube("Halo highlight",[(s*.289,.823,-.27),(s*.28,.866,-.07),(s*.226,.861,.134)],.0065,pearl)
        tube("Mirror stalk",[(s*.285,.484,.364),(s*.44,.572,.418),(s*.515,.595,.38)],.013,black)
        loft("Mirror shell",[(.455,s*.533,.567,.623,.053),(.412,s*.54,.557,.635,.074),(.343,s*.54,.573,.626,.06)],mint)
    tube("Halo centre pylon",[(0,.587,.515),(0,.70,.447),(0,.803,.363)],.022,black,n=14)
    # Helmet with a distinct visor band.
    loft("Driver helmet",[(-.10,0,.504,.564,.049),(-.15,0,.493,.691,.095),(-.245,0,.482,.748,.119),(-.337,0,.491,.729,.104),(-.397,0,.529,.664,.061)],pearl,exponent=.89)
    loft("Driver visor",[(-.094,0,.562,.608,.048),(-.127,0,.57,.638,.079),(-.196,0,.584,.659,.113),(-.272,0,.60,.662,.12)],visor)
    steer=m.node("STEER",root,translation=[0,.495,.192])
    tube("Steering yoke",[(-.104,.043,0),(-.127,.032,0),(-.12,-.047,0),(-.077,-.062,0),(.077,-.062,0),(.12,-.047,0),(.127,.032,0),(.104,.043,0)],.016,black,steer)
    loft("Steering dash",[(-.012,0,-.037,.035,.089),(.018,0,-.035,.035,.088)],black,steer)
    loft("Display",[(-.014,0,-.018,.022,.057),(-.012,0,-.018,.023,.057)],mint,steer,exponent=.28)
    for s in [-1,1]:
        for i,mat in enumerate([red,mint,pearl]):
            tube("Wheel switch",[(s*(.072+i*.008),.022-i*.017,-.013),(s*(.072+i*.008),.022-i*.017,-.020)],.004,mat,steer)
    # Four independent hubs, rounded slicks, wheel discs and centre-lock hardware.
    centres={}; widths={}; radii={}
    for front in [True,False]:
        z=1.7842 if front else -1.7842
        half=.1525 if front else .2025
        for s in [-1,1]:
            x=s*(.7891 if front else .8006)
            suffix=("L" if s>0 else "R")+("F" if front else "R")
            name="WHEEL_"+suffix; centres[name]=[x,.36,z]; widths[suffix]=half; radii[suffix]=.36
            w=m.node(name,root,translation=centres[name])
            prof=[(-half,.223),(-half,.290),(-half*.95,.327),(-half*.78,.352),(-half*.55,.359),(-half*.27,.36),(half*.27,.36),(half*.55,.359),(half*.78,.352),(half*.95,.327),(half,.290),(half,.223)]
            wheel_surface(name+"_TYRE",prof,rubber,w)
            hub=m.node(name+"_RIM",w)
            wheel_surface("Forged rim",[(s*(half-.024),.018),(s*(half-.021),.222),(s*(half+.001),.229),(s*(half+.008),.222),(s*(half+.010),.019)],rim,hub)
            for r,h,mat in [(.261,.0026,pearl),(.277,.0037,ember),(.205,.003,alu)]:
                xf=s*(half+.0015 if r>.23 else half+.011)
                wheel_surface("Sidewall band",[(xf+s*(math.sin(a)*h),r+math.cos(a)*h) for a in np.linspace(0,tau,11)],mat,hub,cap=False)
            for k in range(14):
                a=k*tau/14
                profile=[(r*math.cos(a+d),r*math.sin(a+d)) for r,d in [(.08,0),(.19,.041),(.197,.147),(.112,.096)]]
                plate("Wheel ventilation slot",profile,"x",s*(half+.011),s*(half+.013),dark,hub)
            wheel_surface("Centre lock",[(s*(half+.012),.048),(s*(half+.031),.038),(s*(half+.036),.018)],alu,hub,12)
            for y in [.202,.401]:
                for dz in [-.28,.28]:
                    inner=.078 if front else .112
                    tube("Carbon wishbone",[(s*inner,.328 if front else .274,z+dz),(s*(abs(x)-.125),y,z)],.016,black)
            tube("Pushrod",[(s*.080,.379 if front else .31,z+.14),(s*(abs(x)-.105),.225,z)],.011,alu)
    # Swept front wing and spoon-shaped rear wing. All foils have a closed cross-section.
    for i in range(3):
        sections=[]
        for x in [-.985,-.86,-.62,-.33,0,.33,.62,.86,.985]:
            f=abs(x)
            sections.append((x,.102+.042*f+.056*i+(f**3)*.032,2.78-.23*f-.143*i,.29-.035*i,.045+.021*f+.009*i))
        foil("Front wing element",sections,black if i<2 else ember)
    for s in [-1,1]:
        plate("Front endplate",[(.113,2.565),(.186,2.60),(.314,2.37),(.377,2.01),(.19,2.004),(.12,2.23)],"x",s*.972,s*.993,ember)
        tube("Front wing pinstripe",[(s*.994,.203,2.54),(s*.994,.279,2.36),(s*.994,.344,2.03)],.007,pearl)
        tube("Rear wing pillar",[(s*.105,.275,-1.94),(s*.12,.37,-2.13),(s*.122,.753,-2.13),(s*.14,.81,-2.15)],.027,black,n=12)
        plate("Rear endplate",[(.53,-2.07),(.77,-1.996),(.902,-2.07),(.934,-2.46),(.864,-2.51),(.51,-2.40)],"x",s*.557,s*.577,ember)
        tube("Rear endplate slash",[(s*.582,.57,-2.32),(s*.582,.70,-2.21),(s*.582,.852,-2.12)],.010,mint)
    for i in range(2):
        foil("Rear aerofoil",[(x,.682+i*.098+.125*(abs(x)/.566)**2,-2.006-i*.17-.038*(abs(x)/.566),.272-i*.046,.07) for x in [-.566,-.49,-.32,0,.32,.49,.566]],black if i==0 else pearl)
    foil("Beam wing",[(x,.32+.061*abs(x),-2.04,.25,.079) for x in [-.52,0,.52]],black)
    for x in [-.39,-.22,0,.22,.39]:
        plate("Diffuser strake",[(.072,-1.74),(.079,-2.28),(.227,-2.30),(.149,-2.01)],"x",x-.009,x+.009,black)
    loft("Rain light",[(-2.23,0,.218,.29,.033),(-2.25,0,.219,.29,.033)],red,exponent=.32)
    # Hand-drawn race number, inset on both sidepods, legible from either side.
    strokes=[[(0,.98),(0,.48),(.48,.48)],[(.39,1),(.39,0)],[(.65,.99),(1.12,.99),(1.1,.57),(.77,.50),(1.09,.49),(1.07,.04),(.61,.04)]]
    for s in [-1,1]:
        for stroke in strokes:
            points=[]
            for u,v in stroke:
                z=-.08-s*(u-.55)*.165
                points.append([s*(.81+.013*(z+.08)),.353+v*.090,z])
            tube("Number 43",points,.007,pearl,n=8)
    camera_values={"cockpit":([0,.739,-.095],-5,62),"tcam":([0,1.06,-.91],-9,65),
                   "dash":([0,.65,.085],-10,58),"bumper":([0,.26,2.65],0,65),
                   "nearChase":([0,1.72,-5.95],-9,62),"farChase":([0,2.55,-8.4],-12,64)}
    m.nodes[root]["extras"]=dict(wheelCentres=centres,tyreRadius=radii,tyreHalfWidth=widths,wheelbaseM=3.5684,
        cameras={name:dict(pos=p,pitchDeg=deg,fov=fov) for name,(p,deg,fov) in camera_values.items()})
    return m


if __name__=="__main__":
    target=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("kestrel-f43.glb")
    build().write(target)
