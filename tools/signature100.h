#pragma once
#include <mbedtls/pk.h>
#include <mbedtls/sha256.h>
static bool prismaSignature100(const unsigned char* manifest,size_t len,const unsigned char* sig,size_t siglen,const char* trustedPem){
 if(!manifest||!len||len>16384||!sig||!siglen||siglen>80||!trustedPem||!*trustedPem)return false;
 unsigned char digest[32];
 if(mbedtls_sha256(manifest,len,digest,0)!=0)return false;
 mbedtls_pk_context pk;mbedtls_pk_init(&pk);
 bool ok=mbedtls_pk_parse_public_key(&pk,(const unsigned char*)trustedPem,strlen(trustedPem)+1)==0;
 if(ok)ok=mbedtls_pk_can_do(&pk,MBEDTLS_PK_ECDSA)&&mbedtls_pk_get_bitlen(&pk)==256;
 if(ok)ok=mbedtls_pk_verify(&pk,MBEDTLS_MD_SHA256,digest,sizeof(digest),sig,siglen)==0;
 mbedtls_pk_free(&pk);return ok;
}
