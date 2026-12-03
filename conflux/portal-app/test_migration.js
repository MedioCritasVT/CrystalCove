"use strict";
const fs=require("node:fs"),assert=require("node:assert/strict"),vm=require("node:vm"),crypto=require("node:crypto");
const html=fs.readFileSync(__dirname+"/apps/migration.html","utf8");
const code=html.match(/<script>([\s\S]*?)<\/script>/)[1],sandbox={module:{exports:{}},TextEncoder,TextDecoder,Blob,Uint8Array,Uint32Array,DataView,crypto:crypto.webcrypto,DecompressionStream,Map,Set,URL};
vm.runInNewContext(code,sandbox);
const m=sandbox.module.exports, bytes=x=>new TextEncoder().encode(x);
(async()=>{
const base=new Map([["keep.txt",bytes("same")],["changed.txt",bytes("before")],["deleted.txt",bytes("old")],["sub/binary.bin",new Uint8Array([0,255,2])]]);
const local=new Map([["keep.txt",bytes("same")],["changed.txt",bytes("after")],["sub/binary.bin",new Uint8Array([0,255,2])],["personal/private.txt",bytes("new personal")],["empty",bytes("")]]);
const d=await m.compare(base,local,true);assert.equal(d.unchanged,2);assert.equal(d.manifestFiles.length,3);assert.equal(d.deleted.length,1);assert.equal(d.deleted[0],"deleted.txt");
const digest=await m.fingerprint(base),manifest=m.buildManifest({commit:"fixture"},digest,d);
const entries=new Map(d.payload);entries.set("manifest.json",bytes(JSON.stringify(manifest)));
const archive=await m.zipRead(m.zipWrite(entries)),restored=await m.reconstruct(base,archive);
assert.equal(await m.fingerprint(restored.out),await m.fingerprint(local));assert.equal(restored.out.size,5);
const noDelete=await m.compare(base,local,false);assert.equal(noDelete.deleted.length,0);
const mismatched=new Map(base);mismatched.set("keep.txt",bytes("other"));await assert.rejects(m.reconstruct(mismatched,archive),/fingerprint differs/);
const corrupt=new Map(archive);corrupt.set("files/changed.txt",bytes("xxxxx"));await assert.rejects(m.reconstruct(base,corrupt),/integrity failed/);
const unexpected=new Map(archive);unexpected.set("extra",bytes("x"));await assert.rejects(m.reconstruct(base,unexpected),/Unexpected ZIP entries/);
for(const p of ["../evil","a/../../evil","/absolute","C:/file","a\\b","a//b","a/./b"]){assert.equal(m.pathOK(p),false);assert.throws(()=>m.zipWrite(new Map([[p,bytes("x")]])),/Unsafe archive path/)}
const source=new Map([["repo-sha/sub/file",bytes("a")],["repo-sha/other",bytes("b")],["repo-sha/sub/.git/config",bytes("secret")]]);const subtree=m.referenceTree(source,true,"sub");assert.equal(subtree.size,1);assert.equal(await m.sha(subtree.get("file")),await m.sha(bytes("a")));
const wrong=new Map([["a",bytes("x")],["a/b",bytes("y")]]);assert.throws(()=>m.treeCheck(wrong),/File\/folder conflict/);
const malformed=new Uint8Array(await m.zipWrite(new Map([["a",bytes("hello")]])).arrayBuffer());malformed[31]^=1;await assert.rejects(m.zipRead(new Blob([malformed])),/CRC\/size mismatch/);
console.log("Migration round trip, binary integrity, deletion policy, reference matching, path validation and corruption checks passed.");
})().catch(e=>{console.error(e);process.exitCode=1});
