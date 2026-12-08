export async function normalizeKitImage(file) {
 if (!file || !['image/png','image/jpeg','image/webp'].includes(file.type) || file.size < 1 || file.size > 2*1024*1024) throw new Error('Imagen PNG, JPEG o WebP de hasta 2 MB');
 const bitmap = await createImageBitmap(file);
 try {
  if (!bitmap.width || !bitmap.height || bitmap.width*bitmap.height > 16000000) throw new Error('Dimensiones no válidas');
  const scale = Math.min(1,320/Math.max(bitmap.width,bitmap.height));
  const canvas = document.createElement('canvas');
  canvas.width=Math.max(1,Math.round(bitmap.width*scale));
  canvas.height=Math.max(1,Math.round(bitmap.height*scale));
  canvas.getContext('2d').drawImage(bitmap,0,0,canvas.width,canvas.height);
  const result=canvas.toDataURL('image/webp',0.82);
  if (!/^data:image\/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+$/.test(result)||result.length>180000) throw new Error('Imagen demasiado grande tras optimizar');
  return result;
 } finally { bitmap.close(); }
}
