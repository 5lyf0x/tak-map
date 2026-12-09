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
class ChatVectorI017 {
 static byte[] b(String x){return Base64.getDecoder().decode(x);}
 static byte[] t(String x){return x.getBytes(StandardCharsets.UTF_8);}
 static byte[] cat(byte[]... args)throws Exception{ByteArrayOutputStream o=new ByteArrayOutputStream();for(byte[] a:args)o.write(a);return o.toByteArray();}
 static byte[] hash(byte[] a)throws Exception{return MessageDigest.getInstance("SHA-256").digest(a);}
 static byte[] mac(byte[] k,byte[] a)throws Exception{Mac m=Mac.getInstance("HmacSHA256");m.init(new SecretKeySpec(k,"HmacSHA256"));return m.doFinal(a);}
 static PublicKey pub(KeyFactory f,ECParameterSpec p,byte[] a)throws Exception{return f.generatePublic(new ECPublicKeySpec(new ECPoint(new BigInteger(1,Arrays.copyOfRange(a,1,33)),new BigInteger(1,Arrays.copyOfRange(a,33,65))),p));}
 static byte[] fixed(BigInteger x){byte[] a=x.toByteArray(),z=new byte[32];System.arraycopy(a,Math.max(0,a.length-32),z,32-Math.min(a.length,32),Math.min(a.length,32));return z;}
 static String quote(String s){StringBuilder o=new StringBuilder("\"");for(int i=0;i<s.length();i++){char c=s.charAt(i);switch(c){case '"':o.append("\\\"");break;case '\\':o.append("\\\\");break;case '\b':o.append("\\b");break;case '\t':o.append("\\t");break;case '\n':o.append("\\n");break;case '\f':o.append("\\f");break;case '\r':o.append("\\r");break;default:if(c<32)o.append(String.format(Locale.ROOT,"\\u%04x",(int)c));else if(Character.isHighSurrogate(c)){if(i+1==s.length()||!Character.isLowSurrogate(s.charAt(i+1)))throw new IllegalArgumentException("invalid scalar");o.append(c).append(s.charAt(++i));}else if(Character.isLowSurrogate(c))throw new IllegalArgumentException("invalid scalar");else o.append(c);}}return o.append('"').toString();}
 static String jcs(Object o){if(o==null)return "null";if(o instanceof String)return quote((String)o);if(o instanceof Boolean)return o.toString();if(o instanceof Long||o instanceof Integer){long n=((Number)o).longValue();if(n<0||n>9007199254740991L)throw new IllegalArgumentException("unsafe integer");return Long.toString(n);}if(o instanceof List){StringJoiner a=new StringJoiner(",","[","]");for(Object x:(List<?>)o)a.add(jcs(x));return a.toString();}if(o instanceof Map){TreeMap<String,Object> sorted=new TreeMap<>();for(Map.Entry<?,?> e:((Map<?,?>)o).entrySet()){if(!(e.getKey() instanceof String))throw new IllegalArgumentException("non-string key");sorted.put((String)e.getKey(),e.getValue());}StringJoiner a=new StringJoiner(",","{","}");for(Map.Entry<String,Object> e:sorted.entrySet())a.add(quote(e.getKey())+":"+jcs(e.getValue()));return a.toString();}throw new IllegalArgumentException("unsupported value");}
 static String str64(String s){return new String(b(s),StandardCharsets.UTF_8);}
 public static void main(String[] v)throws Exception{
  AlgorithmParameters ap=AlgorithmParameters.getInstance("EC");ap.init(new ECGenParameterSpec("secp256r1"));ECParameterSpec p=ap.getParameterSpec(ECParameterSpec.class);KeyFactory f=KeyFactory.getInstance("EC");
  // Build header and body from independent typed input fields, never Python canonical bytes.
  Map<String,Object> h=new HashMap<>();h.put("v",1);h.put("kind","msg");h.put("meshId",v[0]);h.put("endpointId",v[1]);h.put("seq",Long.parseLong(v[2]));h.put("createdAtMs",Long.parseLong(v[3]));h.put("callsign",str64(v[4]));h.put("audience","direct");String first=v[1].compareTo(v[5])<0?v[1]:v[5],second=first.equals(v[1])?v[5]:v[1];h.put("conversationId","d:"+v[0]+":"+first+":"+second);h.put("recipient",v[5]);byte[] header=t(jcs(h));Map<String,Object> payload=new HashMap<>();payload.put("epk",v[6]);payload.put("iv",v[7]);payload.put("ct",v[8]);h.put("payload",payload);byte[] body=t(jcs(h));
  UUID mid=UUID.fromString(v[0]);byte[] mesh=java.nio.ByteBuffer.allocate(16).putLong(mid.getMostSignificantBits()).putLong(mid.getLeastSignificantBits()).array(),sig=b(v[9]),sender=b(v[10]),ep=b(v[6]),recipient=b(v[11]);
  System.out.println(Base64.getEncoder().encodeToString(header));System.out.println(Base64.getEncoder().encodeToString(body));
  Signature s=Signature.getInstance("SHA256withECDSAinP1363Format");s.initVerify(pub(f,p,sender));s.update(cat(t("TMS5-SIGN\0"),body));if(!s.verify(sig))throw new Exception("Python signature invalid");
  KeyAgreement ka=KeyAgreement.getInstance("ECDH");ka.init(f.generatePrivate(new ECPrivateKeySpec(new BigInteger(v[12],16),p)));ka.doPhase(pub(f,p,ep),true);byte[] z=ka.generateSecret();byte[] suffix=cat(header,ep,recipient),salt=hash(cat(t("TMS5-DM-SALT\0"),mesh)),key=mac(mac(salt,z),cat(t("TMS5-DM-KEY\0"),suffix,new byte[]{1}));Cipher c=Cipher.getInstance("AES/GCM/NoPadding");c.init(Cipher.DECRYPT_MODE,new SecretKeySpec(key,"AES"),new GCMParameterSpec(128,b(v[7])));c.updateAAD(cat(t("TMS5-DM-AAD\0"),suffix));System.out.println(Base64.getEncoder().encodeToString(c.doFinal(b(v[8]))));
  s.initSign(f.generatePrivate(new ECPrivateKeySpec(new BigInteger(v[13],16),p)));s.update(cat(t("TMS5-SIGN\0"),body));byte[] raw=s.sign();BigInteger rr=new BigInteger(1,Arrays.copyOfRange(raw,0,32)),ss=new BigInteger(1,Arrays.copyOfRange(raw,32,64));if(ss.compareTo(p.getOrder().shiftRight(1))>0)ss=p.getOrder().subtract(ss);System.out.println(Base64.getEncoder().encodeToString(cat(fixed(rr),fixed(ss))));
 }
}
