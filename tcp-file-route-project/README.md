# TCP File Routing Project (sender → server → receiver)

Bu layihə universitetin `Paylanmış Sistemlər` tapşırığına uyğundur:
- 3 konteyner: sender, server, receiver. :contentReference[oaicite:3]{index=3}
- Fayl TCP üzərindən header + chunk-lərlə ötürülür (2 byte filename length, N byte filename, 8 byte filesize, sonra binar). :contentReference[oaicite:4]{index=4}
- Hər service öz `*.log` faylını yazır (`/logs` mount-ed).
- Sender və Receiver üçün `./data/sender` və `./data/receiver` host-da mount edilir.
- Sha256 və fayl ölçüsü müqayisəsi ilə bütövlük yoxlanılır.


