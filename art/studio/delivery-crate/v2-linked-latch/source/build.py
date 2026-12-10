from pathlib import Path
import argparse,struct,hashlib,json
def build(raw):
 assert hashlib.sha256(raw).hexdigest()=="92277c877f9a1564f2525ae6e36840ec28b478cea7974aaa70b20f96d5e283a8", "Expected pinned delivery crate"
 L=struct.unpack_from('<I',raw,12)[0];J=json.loads(raw[20:20+L]);B=raw[28+L:]
 assert J['scenes']==[{'name':'Scene','nodes':[0,1,2]}]
 y,z=.299,-.196
 ly,lz=.328,.130
 J['nodes']=[
  {'name':'DeliveryCrate','children':[1,2]},
  {'name':'DeliveryCrateFixed','mesh':1},
  {'name':'RearLidHinge','translation':[0,y,z],'children':[3,4],'extras':{'axis':[1,0,0],'openingSign':-1}},
  {'name':'EditableWoodLid','mesh':0,'translation':[0,-y,-z]},
  {'name':'FrontLatchPin','translation':[0,ly-y,lz-z],'children':[5],'extras':{'axis':[1,0,0],'openingSign':-1}},
  {'name':'EditableBronzeLatch','mesh':2,'translation':[0,-ly,-lz]},
 ]
 J['scenes'][0]['nodes']=[0]
 S=json.dumps(J,separators=(',',':')).encode();S+=b' '*(-len(S)%4)
 N=28+len(S)+len(B)
 return struct.pack('<4sIII4s',b'glTF',2,N,len(S),b'JSON')+S+struct.pack('<I4s',len(B),b'BIN\0')+B
if __name__=='__main__':
 cli=argparse.ArgumentParser()
 cli.add_argument('original',type=Path);cli.add_argument('output',type=Path)
 a=cli.parse_args();a.output.write_bytes(build(a.original.read_bytes()))
