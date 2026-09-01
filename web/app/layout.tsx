import type { Metadata } from "next";
import { Archivo, JetBrains_Mono, Source_Serif_4 } from "next/font/google";
import "./globals.css";

/*
  Three faces, three jobs.

  Archivo carries the interface: a technical grotesque with tight tracking that
  holds up in dense chrome. Source Serif is Arjun's voice, and that is the most
  important type decision in the product, because a serif makes the peer read
  as a person rather than as a system message. JetBrains Mono renders every
  step trace without exception, since working has to align vertically or the
  divergence between the two paths is invisible.
*/

const archivo = Archivo({
  variable: "--font-archivo",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
});

const sourceSerif = Source_Serif_4({
  variable: "--font-source-serif",
  subsets: ["latin"],
  weight: ["400", "600"],
  style: ["normal", "italic"],
});

const jetbrains = JetBrains_Mono({
  variable: "--font-jetbrains",
  subsets: ["latin"],
  weight: ["400", "500", "700"],
});

export const metadata: Metadata = {
  title: "DARPAN — Learn by repairing the rule",
  description:
    "A diagnostic AI classmate that mirrors your mathematical misconception so you can teach your way out of it.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${archivo.variable} ${sourceSerif.variable} ${jetbrains.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">{children}</body>
    </html>
  );
}
