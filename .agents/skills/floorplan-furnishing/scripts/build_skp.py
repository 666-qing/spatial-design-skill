"""Write layout solids with a user-installed Windows SketchUp C API and reopen the SKP."""
import argparse
import ctypes as C
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory


class Point(C.Structure):
    _fields_ = [(a,C.c_double) for a in "xyz"]


class Bounds(C.Structure):
    _fields_ = [("low",Point),("high",Point)]


def write(source, dest, library):
    if os.name!="nt" or not library.is_file():
        raise ValueError("Provide a local Windows SketchUpAPI.dll matching Python's bitness")
    if dest.exists() or dest.suffix.lower()!=".skp":
        raise ValueError("Choose a new .skp file")
    data = json.loads(source.read_text("utf8"))
    solids = data["solids"]
    if data["units"]!="mm" or not solids or len({s["id"] for s in solids})!=len(solids):
        raise ValueError("Expected nonempty mm solids with unique IDs")
    dest.parent.mkdir(parents=True,exist_ok=True)
    with os.add_dll_directory(str(library.parent.resolve())), TemporaryDirectory(dir=dest.parent) as tmp:
        api = C.CDLL(str(library.resolve()))
        ref = C.c_void_p
        ref_out = C.POINTER(ref)
        size = C.c_size_t
        signatures = {
            "SUModelCreate":[ref_out],"SUModelRelease":[ref_out],
            "SUModelGetEntities":[ref,ref_out],"SUModelSaveToFile":[ref,C.c_char_p],
            "SUModelCreateFromFile":[ref_out,C.c_char_p],"SUGroupCreate":[ref_out],
            "SUGroupSetName":[ref,C.c_char_p],"SUGroupGetEntities":[ref,ref_out],
            "SUEntitiesAddGroup":[ref,ref],"SUGeometryInputCreate":[ref_out],
            "SUGeometryInputSetVertices":[ref,size,C.POINTER(Point)],
            "SULoopInputCreate":[ref_out],"SULoopInputAddVertexIndex":[ref,size],
            "SUGeometryInputAddFace":[ref,ref_out,C.POINTER(size)],
            "SUEntitiesFill":[ref,ref,C.c_bool],"SUGeometryInputRelease":[ref_out],
            "SUEntitiesGetNumGroups":[ref,C.POINTER(size)],
            "SUEntitiesGetNumFaces":[ref,C.POINTER(size)],
            "SUEntitiesGetGroups":[ref,size,ref_out,C.POINTER(size)],
            "SUEntitiesGetBoundingBox":[ref,C.POINTER(Bounds)],
            "SUStringCreate":[ref_out],"SUGroupGetName":[ref,ref_out],
            "SUStringGetUTF8Length":[ref,C.POINTER(size)],
            "SUStringGetUTF8":[ref,size,C.c_char_p,C.POINTER(size)],"SUStringRelease":[ref_out]}
        for name,params in signatures.items():
            fn = getattr(api,name)
            fn.argtypes,fn.restype = params,C.c_int
        for name in ("SUInitialize","SUTerminate"):
            fn = getattr(api,name)
            fn.argtypes,fn.restype = [],None
        def call(name,*args):
            status = getattr(api,name)(*args)
            if status:
                raise RuntimeError(f"{name}: SUResult {status}")
        def output(name,*args):
            handle=ref()
            call(name,*args,C.byref(handle))
            return handle
        def count(name,entity):
            n=size()
            call(name,entity,C.byref(n))
            return n.value
        def group_name(group):
            name=output("SUStringCreate")
            try:
                call("SUGroupGetName",group,C.byref(name))
                buf=C.create_string_buffer(count("SUStringGetUTF8Length",name)+1)
                used=size()
                call("SUStringGetUTF8",name,len(buf),buf,C.byref(used))
                return buf.value.decode("utf8")
            finally:
                call("SUStringRelease",C.byref(name))
        model=ref()
        path=Path(tmp)/"layout.skp"
        expected={}
        api.SUInitialize()
        try:
            model=output("SUModelCreate")
            root=output("SUModelGetEntities",model)
            for s in solids:
                key=s["id"]
                ring=s["polygon"]
                n=len(ring)
                z=s["z"]
                zs=s.get("base_z_mm",[z]*n)
                top=max(zs)+s["height"]
                group=output("SUGroupCreate")
                call("SUEntitiesAddGroup",root,group)
                call("SUGroupSetName",group,key.encode("utf8"))
                entities=output("SUGroupGetEntities",group)
                mesh=output("SUGeometryInputCreate")
                try:
                    pts=[Point(x/25.4,y/25.4,(zs[i]+dz)/25.4) for dz in (0,s["height"]) for i,(x,y) in enumerate(ring)]
                    call("SUGeometryInputSetVertices",mesh,len(pts),(Point*len(pts))(*pts))
                    faces=[list(reversed(range(n))),list(range(n,2*n))]
                    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
                    for face in faces:
                        loop=output("SULoopInputCreate")
                        for i in face:
                            call("SULoopInputAddVertexIndex",loop,i)
                        call("SUGeometryInputAddFace",mesh,C.byref(loop),C.byref(size()))
                    call("SUEntitiesFill",entities,mesh,True)
                finally:
                    call("SUGeometryInputRelease",C.byref(mesh))
                xs,ys=zip(*ring)
                expected[key]=(min(xs),min(ys),min(zs),max(xs),max(ys),top)
            call("SUModelSaveToFile",model,str(path.resolve()).encode("utf8"))
            call("SUModelRelease",C.byref(model))
            call("SUModelCreateFromFile",C.byref(model),str(path.resolve()).encode("utf8"))
            root=output("SUModelGetEntities",model)
            n=count("SUEntitiesGetNumGroups",root)
            groups=(ref*n)()
            used=size()
            call("SUEntitiesGetGroups",root,n,groups,C.byref(used))
            if used.value!=len(solids):
                raise ValueError("Saved group count differs")
            for group in groups:
                key=group_name(group)
                entities=output("SUGroupGetEntities",group)
                bounds=Bounds()
                call("SUEntitiesGetBoundingBox",entities,C.byref(bounds))
                actual=[getattr(pt,a)*25.4 for pt in (bounds.low,bounds.high) for a in "xyz"]
                if count("SUEntitiesGetNumFaces",entities)<4 or any(abs(a-b)>.02 for a,b in zip(actual,expected.pop(key))):
                    raise ValueError("Invalid native faces or bounds: "+key)
            if expected:
                raise ValueError("Missing groups after save")
        finally:
            if model.value:
                call("SUModelRelease",C.byref(model))
            api.SUTerminate()
        path.rename(dest)
    print("SKP verified",len(solids))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("destination",type=Path)
    parser.add_argument("--dll",type=Path,required=True)
    args=parser.parse_args()
    write(args.source,args.destination,args.dll)
