import { SITE_NAME } from "@/lib/site";

export default function HomePage() {
  return (
    <main className="relative isolate flex min-h-dvh flex-col justify-end bg-lc-void px-6 py-10 text-white sm:px-16 sm:py-16">
      <img src="/tracks/rwanda_official_short/hero-1600.webp" alt="" className="absolute inset-0 -z-20 h-full w-full object-cover" />
      <div className="absolute inset-0 -z-10 bg-linear-to-t from-black via-black/60 to-transparent" />
      <div className="max-w-2xl">
        <h1 className="lc-disp mb-4 text-5xl sm:text-7xl">{SITE_NAME}</h1>
        <p className="mb-8 text-lg">Race the Mercedes W17, Kestrel F43, LC25 and LC26 at Spa-Francorchamps and RISE Motordrome.</p>
        <a href="/play" className="inline-block rounded-md bg-white px-7 py-3 font-bold text-black">Play single-player</a>
        <footer className="mt-12 text-sm leading-6">
          An independent fork based on <a className="underline" href="https://librecorsa.org">LibreCorsa</a>. RISE Motordrome by Alp Yalay (LibreCorsa).
          <nav aria-label="Project information" className="mt-1 flex flex-wrap gap-x-4 underline">
            <a href="/cars/kestrel-f43/showroom.html">Kestrel F43 showroom</a><a href="/cars">Cars</a><a href="/circuits">Circuits</a><a href="https://github.com/LIL443/librecorsa/tree/vercel-racing">Source code</a><a href="https://github.com/LIL443/librecorsa/blob/vercel-racing/CREDITS.md">Credits</a><a href="https://github.com/LIL443/librecorsa/blob/vercel-racing/public/tracks/rwanda_official/LICENSE.md">RISE license</a>
          </nav>
        </footer>
      </div>
    </main>
  );
}
