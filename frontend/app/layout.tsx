import "leaflet/dist/leaflet.css";
import "leaflet.markercluster/dist/MarkerCluster.css";
import "leaflet.markercluster/dist/MarkerCluster.Default.css";
import "./globals.css";
import type { Metadata } from "next";
import { AuthProvider } from "@/lib/auth";
import { LangProvider } from "@/lib/lang";
import Nav from "@/components/Nav";

export const metadata: Metadata = { title: "CITYMIND - Smart City Management", description: "Report city problems, track fixes, and coordinate service teams on an interactive map.", icons: { icon: "/icon.svg", apple: "/icon-192.png" }, manifest: "/manifest.webmanifest" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <LangProvider>
          <AuthProvider>
            <Nav />
            <main>{children}</main>
          </AuthProvider>
        </LangProvider>
      <footer style={{textAlign:"center",padding:"14px 16px",fontSize:13,opacity:0.75}}><span dir="rtl" lang="ar">© احمد عصام محمد توفيق حسن</span></footer></body>
    </html>
  );
}
