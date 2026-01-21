import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Sparkles, ImageIcon, Download, Eye } from "lucide-react";
import { useState } from "react";
import { Spinner } from "@/components/ui/spinner";
import { useJob } from "@/hooks/useJob";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import { buildUrl, cn } from "@/lib/utils";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Palette } from "lucide-react";
import type { PromptStyle } from "@/contracts/jobs-contract";
import { PROMPT_STYLES } from "@/lib/constants";
import HashLoader from "@/components/shared/HashLoader";
import { GenerateButton } from "@/components/shared/GenerateButton";
import { useFile } from "@/hooks/useFile";

export const App = () => {
  const [prompt, setPrompt] = useState("");
  const [isOpenDialog, setIsOpenDialog] = useState<boolean>(false);
  const [promptStyle, setPromptStyle] = useState<PromptStyle>("concept");

  const { imgUrl, generateImage, isLoading } = useJob();
  const { downloadImage } = useFile();

  const handleGenerate = async ({ upgrade }: { upgrade: boolean }) => {
    await generateImage(
      {
        lang: "Русский",
        prompt: prompt,
        style: promptStyle,
      },
      upgrade,
    );
  };

  return (
    <div className="min-h-screen min-w-full bg-linear-to-br from-background via-background to-secondary/20">
      <div className="container mx-auto px-2 sm:px-4 py-4 sm:py-8 md:py-12 lg:py-16">
        <Card className="py-0 my-0 shadow-2xl border-border/50 overflow-hidden">
          <CardContent className="p-3 sm:p-4 md:p-8 space-y-4 sm:space-y-6 md:space-y-8">
            <div className="space-y-2 sm:space-y-3">
              <div className="flex items-center justify-between">
                <Label className="text-sm sm:text-base md:text-lg font-semibold flex items-center gap-2">
                  <ImageIcon className="w-4 h-4 sm:w-5 sm:h-5" />
                  Пример результата
                </Label>
              </div>
              <div className="relative group rounded-xl sm:rounded-2xl overflow-hidden border-2 border-border/50">
                <div
                  className={cn(
                    "w-full flex justify-center items-center",
                    imgUrl && !isLoading
                      ? ""
                      : "min-h-50 sm:min-h-75 md:min-h-100 lg:min-h-125 xl:min-h-137.5",
                    isLoading && "animate-pulse-blur",
                  )}
                >
                  {isLoading ? (
                    <HashLoader size={80} />
                  ) : imgUrl ? (
                    <img
                      className="w-full h-auto object-contain"
                      src={buildUrl(imgUrl)}
                      alt="Пример сгенерированного изображения"
                    />
                  ) : (
                    <p className="text-base sm:text-lg lg:text-2xl text-center px-4">
                      Здесь будет ваша картинка
                    </p>
                  )}
                </div>

                {imgUrl && (
                  <div className="flex absolute bottom-2 right-2 sm:bottom-4 sm:right-4 opacity-100 sm:opacity-0 group-hover:opacity-100 transition-opacity duration-300 gap-1 sm:gap-2">
                    <Button
                      onClick={() => setIsOpenDialog(true)}
                      className="cursor-pointer text-xs sm:text-sm"
                      variant="secondary"
                      size="sm"
                    >
                      <Eye className="w-3 h-3 sm:w-4 sm:h-4" />
                      <span className="hidden xs:inline">Предпросмотр</span>
                    </Button>
                    <Button
                      className="cursor-pointer text-xs sm:text-sm"
                      variant="secondary"
                      size="sm"
                      onClick={() => downloadImage(imgUrl)}
                    >
                      <Download className="w-3 h-3 sm:w-4 sm:h-4" />
                      <span className="hidden xs:inline">Скачать</span>
                    </Button>
                  </div>
                )}
              </div>
            </div>

            <div className="space-y-4 sm:space-y-6 md:space-y-8">
              <div className="grid gap-3 sm:gap-4 md:gap-6">
                <div className="flex flex-col lg:flex-row justify-between gap-4 lg:gap-6 w-full">
                  <div className="space-y-2 w-full lg:flex-1">
                    <Label
                      htmlFor="description"
                      className="text-sm sm:text-base md:text-lg font-semibold"
                    >
                      Описание для генерации
                    </Label>
                    <Textarea
                      id="description"
                      placeholder="Опишите детали изображения, стиль, цвета, настроение..."
                      className="min-h-25 sm:min-h-30 md:min-h-37.5 text-sm sm:text-base resize-none"
                      value={prompt}
                      onChange={(e) => setPrompt(e.target.value)}
                    />
                    <p className="text-xs sm:text-sm text-muted-foreground">
                      Чем детальнее описание, тем лучше результат
                    </p>
                  </div>
                  <div className="flex flex-col gap-2 w-full lg:w-auto">
                    <Label
                      htmlFor="style"
                      className="text-sm sm:text-base md:text-lg font-semibold flex items-center gap-2"
                    >
                      <Palette className="w-4 h-4 sm:w-5 sm:h-5" />
                      Стиль
                    </Label>
                    <Select
                      value={promptStyle}
                      onValueChange={(val) =>
                        setPromptStyle(val as PromptStyle)
                      }
                    >
                      <SelectTrigger className="w-full lg:w-55 h-10 sm:h-11 text-sm sm:text-base">
                        <SelectValue placeholder="Выберите стиль" />
                      </SelectTrigger>
                      <SelectContent>
                        {Object.entries(PROMPT_STYLES).map(([key, value]) => (
                          <SelectItem
                            key={key}
                            value={key}
                            className="text-sm sm:text-base py-2.5 cursor-pointer"
                          >
                            {value}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </div>
              </div>

              <div className="flex flex-col sm:flex-row gap-3 sm:gap-4 justify-center items-center">
                {isLoading ? (
                  <GenerateButton disabled>
                    <Spinner className="w-4 h-4 sm:w-5 sm:h-5" />
                    Генерация...
                  </GenerateButton>
                ) : imgUrl ? (
                  <div className="flex flex-col sm:flex-row gap-3 sm:gap-4 justify-center items-center w-full sm:w-auto">
                    <GenerateButton
                      disabled={isLoading || !prompt.trim()}
                      onClick={() => handleGenerate({ upgrade: true })}
                    >
                      <Sparkles className="w-4 h-4 sm:w-5 sm:h-5" />
                      Улучшить изображение
                    </GenerateButton>
                    <GenerateButton
                      disabled={isLoading || !prompt.trim()}
                      onClick={() => handleGenerate({ upgrade: false })}
                    >
                      <Sparkles className="w-4 h-4 sm:w-5 sm:h-5" />
                      Сгенерировать изображение
                    </GenerateButton>
                  </div>
                ) : (
                  <GenerateButton
                    onClick={() => handleGenerate({ upgrade: false })}
                    disabled={isLoading || !prompt.trim()}
                  >
                    <Sparkles className="w-4 h-4 sm:w-5 sm:h-5" />
                    Сгенерировать изображение
                  </GenerateButton>
                )}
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
          <DialogContent className="w-[95vw] sm:w-[90vw] md:min-w-[80vw] max-w-[95vw] min-h-auto p-2 sm:p-4">
            <img
              className="w-full h-auto aspect-video object-contain"
              src={buildUrl(imgUrl)}
              alt=""
            />
          </DialogContent>
        </Dialog>
      )}
    </div>
  );
};
