import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Sparkles, ImageIcon, Download, Eye } from "lucide-react";
import { useState } from "react";
import { Spinner } from "@/components/ui/spinner";
import { useJob } from "@/hooks/useJob";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import { buildUrl } from "@/lib/utils";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import type { PromptStyle } from "@/contracts/jobs-contract";
import { PROMPT_STYLES } from "@/lib/constants";

export const App = () => {
  const [prompt, setPrompt] = useState("");
  const [isOpenDialog, setIsOpenDialog] = useState<boolean>(false);
  const [promptStyle, setPromptStyle] = useState<PromptStyle>("concept");

  const { imgUrl, generateImage, isLoading } = useJob();

  const handleGenerate = async () => {
    await generateImage({
      lang: "Русский",
      prompt: prompt,
      style: promptStyle,
    });
  };

  const handleDownload = () => {
    // if (!imgUrl) return;
    // const link = document.createElement("a");
    // link.href = imgUrl;
    // const fileName =
    //   imgUrl.split("/").pop() || `generated-image-${Date.now()}.jpg`;
    // link.download = fileName;
    // document.body.appendChild(link);
    // link.click();
    // document.body.removeChild(link);
  };

  return (
    <div className="min-h-screen min-w-full bg-linear-to-br from-background via-background to-secondary/20">
      <div className="container mx-auto px-4 py-8 md:py-12 lg:py-16">
        <Card className="py-0 my-0 shadow-2xl border-border/50 overflow-hidden">
          <CardContent className="p-4 md:p-8  space-y-6 md:space-y-8">
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <Label className="text-base md:text-lg font-semibold flex items-center gap-2">
                  <ImageIcon className="w-5 h-5" />
                  Пример результата
                </Label>
              </div>
              <div className="relative group rounded-2xl overflow-hidden border-2 border-border/50">
                <div className="w-full flex justify-center items-center h-30 sm:min-h-50 md:min-h-70 lg:min-h-100  xl:min-h-120 2xl:min-h-110 ">
                  {isLoading ? (
                    <div className="flex items-center gap-4 text-lg lg:text-2xl">
                      <Spinner className="h-12 w-12" />
                      <p>Генерация изображения</p>
                    </div>
                  ) : imgUrl ? (
                    <img
                      className="w-full h-auto aspect-video"
                      src={buildUrl(imgUrl)}
                      alt="Пример сгенерированного изображения"
                    />
                  ) : (
                    <p className="text-lg lg:text-2xl ">
                      Здесь будет ваша картинка
                    </p>
                  )}
                </div>

                {imgUrl && (
                  <div className="flex absolute bottom-4 right-4 opacity-0 group-hover:opacity-100 transition-opacity duration-300 gap-2">
                    <Button
                      onClick={() => setIsOpenDialog(true)}
                      className="cursor-pointer"
                      variant="secondary"
                      size="sm"
                    >
                      <Eye className="w-4 h-4" />
                      Предпросмотр
                    </Button>
                    <Button
                      className="cursor-pointer"
                      variant="secondary"
                      size="sm"
                      onClick={handleDownload}
                    >
                      <Download className="w-4 h-4" />
                      Скачать
                    </Button>
                  </div>
                )}
              </div>
            </div>

            <div className="space-y-6 md:space-y-8">
              <div className="grid gap-4 md:gap-6">
                <div className="flex justify-between gap-5 w-full">
                  <div className="space-y-2 w-full">
                    {" "}
                    <Label
                      htmlFor="description"
                      className="text-base md:text-lg font-semibold"
                    >
                      Описание для генерации
                    </Label>
                    <Textarea
                      id="description"
                      placeholder="Опишите детали изображения, стиль, цвета, настроение..."
                      className="min-h-30 md:min-h-37.5 text-base resize-none"
                      value={prompt}
                      onChange={(e) => setPrompt(e.target.value)}
                    />
                    <p className="text-sm text-muted-foreground">
                      Чем детальнее описание, тем лучше результат
                    </p>
                  </div>
                  <div className="space-y-2">
                    <Label
                      htmlFor="description"
                      className="text-base md:text-lg font-semibold"
                    >
                      Натройки
                    </Label>
                    <Label htmlFor="description" className="text-base">
                      Стиль
                    </Label>
                    <RadioGroup
                      onValueChange={(val) =>
                        setPromptStyle(val as PromptStyle)
                      }
                      className="h-fit"
                      defaultValue={PROMPT_STYLES.concept}
                    >
                      {Object.entries(PROMPT_STYLES).map(([key, value]) => (
                        <div className="flex items-center gap-3">
                          <RadioGroupItem value={key} id={key} />
                          <Label htmlFor={key}>{value}</Label>
                        </div>
                      ))}
                    </RadioGroup>
                  </div>
                </div>
              </div>

              <div className="flex flex-col sm:flex-row gap-4 justify-center items-center">
                <Button
                  onClick={handleGenerate}
                  disabled={isLoading || !prompt.trim()}
                  className=" lg:px-8 lg:py-6 lg:text-lg font-semibold gap-3 transition-all hover:scale-105"
                  size="default"
                >
                  {isLoading ? (
                    <>
                      <Spinner />
                      Генерация...
                    </>
                  ) : (
                    <>
                      <Sparkles className="w-5 h-5" />
                      Сгенерировать изображение
                    </>
                  )}
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {imgUrl && (
        <Dialog
          open={isOpenDialog}
          modal={false}
          onOpenChange={setIsOpenDialog}
        >
          <DialogContent className="min-w-[80vw] min-h-auto">
            <img
              className="w-full h-auto aspect-video"
              src={buildUrl(imgUrl)}
              alt=""
            />
          </DialogContent>
        </Dialog>
      )}
    </div>
  );
};
