import java.security.*;
import java.security.spec.*;
import java.security.interfaces.*;
import javax.crypto.*;
import javax.crypto.spec.*;
import java.math.BigInteger;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.io.*;
// Non-production vector checker; ephemeral test keys passed from Python harness only.
class ChatVectorI016 {
 static byte[] b(String x){return Base64.getDecoder().decode(x);}
 static byte[] t(String x){return x.getBytes(StandardCharsets.UTF_8);}
 static byte[] cat(byte[]... args)throws Exception{ByteArrayOutputStream o=new ByteArrayOutputStream();for(byte[] a:args)o.write(a);return o.toByteArray();}
 static byte[] hash(byte[] a)throws Exception{return MessageDigest.getInstance("SHA-256").digest(a);}
 static byte[] mac(byte[] k,byte[] a)throws Exception{Mac m=Mac.getInstance("HmacSHA256");m.init(new SecretKeySpec(k,"HmacSHA256"));return m.doFinal(a);}
 static PublicKey pub(KeyFactory f,ECParameterSpec p,byte[] a)throws Exception{return f.generatePublic(new ECPublicKeySpec(new ECPoint(new BigInteger(1,Arrays.copyOfRange(a,1,33)),new BigInteger(1,Arrays.copyOfRange(a,33,65))),p));}
 static byte[] fixed(BigInteger x){byte[] a=x.toByteArray(),z=new byte[32];System.arraycopy(a,Math.max(0,a.length-32),z,32-Math.min(a.length,32),Math.min(a.length,32));return z;}
 public static void main(String[] v)throws Exception{
  AlgorithmParameters ap=AlgorithmParameters.getInstance("EC");ap.init(new ECGenParameterSpec("secp256r1"));ECParameterSpec p=ap.getParameterSpec(ECParameterSpec.class);KeyFactory f=KeyFactory.getInstance("EC");
  byte[] body=b(v[0]),sig=b(v[1]),sender=b(v[2]),header=b(v[3]),mesh=b(v[4]),ep=b(v[5]),recipient=b(v[6]);
  Signature s=Signature.getInstance("SHA256withECDSAinP1363Format");s.initVerify(pub(f,p,sender));s.update(cat(t("TMS5-SIGN\0"),body));if(!s.verify(sig))throw new Exception("Python signature invalid");
  KeyAgreement ka=KeyAgreement.getInstance("ECDH");ka.init(f.generatePrivate(new ECPrivateKeySpec(new BigInteger(v[7],16),p)));ka.doPhase(pub(f,p,ep),true);byte[] z=ka.generateSecret();byte[] suffix=cat(header,ep,recipient),salt=hash(cat(t("TMS5-DM-SALT\0"),mesh)),key=mac(mac(salt,z),cat(t("TMS5-DM-KEY\0"),suffix,new byte[]{1}));Cipher c=Cipher.getInstance("AES/GCM/NoPadding");c.init(Cipher.DECRYPT_MODE,new SecretKeySpec(key,"AES"),new GCMParameterSpec(128,b(v[8])));c.updateAAD(cat(t("TMS5-DM-AAD\0"),suffix));System.out.println(Base64.getEncoder().encodeToString(c.doFinal(b(v[9]))));
  s.initSign(f.generatePrivate(new ECPrivateKeySpec(new BigInteger(v[10],16),p)));s.update(cat(t("TMS5-SIGN\0"),body));byte[] raw=s.sign();BigInteger rr=new BigInteger(1,Arrays.copyOfRange(raw,0,32)),ss=new BigInteger(1,Arrays.copyOfRange(raw,32,64));if(ss.compareTo(p.getOrder().shiftRight(1))>0)ss=p.getOrder().subtract(ss);System.out.println(Base64.getEncoder().encodeToString(cat(fixed(rr),fixed(ss))));
 }
}
