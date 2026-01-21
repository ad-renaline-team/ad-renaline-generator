import { fileService } from "@/sevices/file-service";

export const useFile = () => {
    const downloadImage = async (imgUrl: string) => {
        const blob = await fileService.getFile(imgUrl.split("/").pop()?.split(".")[0] || "");
        const imageDataUrl = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = imageDataUrl;
        a.download = `${imgUrl.split("/").pop()}`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
    }
    return {
        downloadImage
    }
}