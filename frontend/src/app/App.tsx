import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import {
  Sparkles,
  Download,
  Eye,
  Pencil,
  Palette,
  ArrowLeft,
  ArrowRight,
  ImageIcon,
  XIcon,
} from "lucide-react";
import { useLayoutEffect, useRef, useState } from "react";
import { Spinner } from "@/components/ui/spinner";
import { useJob } from "@/hooks/useJob";
import { Dialog, DialogClose, DialogContent } from "@/components/ui/dialog";
import { buildUrl, cn } from "@/lib/utils";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import type { MODE, PromptStyle, LahguagesOR } from "@/contracts/jobs-contract";
import { DEFAULT_IMAGE_COUNT, LANGUAGES, PROMPT_STYLES, STEPS, STORIES_LANGUAGES, type Step } from "@/lib/constants";
import HashLoader from "@/components/shared/HashLoader";
import { GenerateButton } from "@/components/shared/GenerateButton";
import { useFile } from "@/hooks/useFile";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";

export const App = () => {
  const [prompt, setPrompt] = useState("");
  const [isOpenDialog, setIsOpenDialog] = useState<boolean>(false);
  const [selectedPreviewImage, setSelectedPreviewImage] = useState<string | null>(null);
  const [promptStyle, setPromptStyle] = useState<PromptStyle>("concept");
  const [languages, setLanguages] = useState<LahguagesOR[]>(["ru", "ru", "ru"]);
  const [currentStep, setCurrentStep] = useState<Step>(1);
  const [upgradePrompt, setUpgradePrompt] = useState("");
  const tabsListRef = useRef<HTMLDivElement | null>(null);
  const defaultTabRef = useRef<HTMLButtonElement | null>(null);
  const storiesTabRef = useRef<HTMLButtonElement | null>(null);

  const {
    imgsUrls,
    mode,
    selectedImageIdx,
    generateImage,
    isLoading,
    reset,
    setMode,
    setSelectedImageIdx,
  } = useJob();
  const { downloadImage } = useFile();

  const isDefaultMode = mode === "default";

  const handleGenerate = async ({
    upgrade,
    promptOverride,
  }: {
    upgrade: boolean;
    promptOverride?: string;
  }) => {
    const promptInput = promptOverride?.trim() || prompt;
    await generateImage(
      {
        languages: isDefaultMode ? languages : STORIES_LANGUAGES,
        prompt: promptInput,
        style: promptStyle,
      },
      upgrade,
    );
  };

  const handleLanguageChange = (index: number, value: LahguagesOR) => {
    setLanguages((prev) => {
      const newLanguages = [...prev];
      newLanguages[index] = value;
      return newLanguages;
    });
  };

  const handleReset = () => {
    setPrompt("");
    setUpgradePrompt("");
    setCurrentStep(1);
    reset();
  };

  const handleImageClick = (url: string) => {
    setSelectedPreviewImage(url);
    setIsOpenDialog(true);
  };

  const handleImageSelect = (index: number) => {
    setSelectedImageIdx(index);
  };

  const handleNextStep = () => {
    if (currentStep === 1 && prompt.trim()) {
      setCurrentStep(2);
    } else if (currentStep === 2) {
      setCurrentStep(3);
      handleGenerate({ upgrade: false });
    }
  };

  const handlePrevStep = () => {
    if (currentStep === 2) {
      setCurrentStep(1);
    } else if (currentStep === 3) {
      setCurrentStep(2);
    }
  };

  const canGoNext = () => {
    if (currentStep === 1) return prompt.trim().length > 0;
    if (currentStep === 2) return true;
    return false;
  };

  const updateTabsPill = () => {
    const list = tabsListRef.current;
    const active = mode === "stories" ? storiesTabRef.current : defaultTabRef.current;
    if (!list || !active) return;
    const listRect = list.getBoundingClientRect();
    const activeRect = active.getBoundingClientRect();
    const left = Math.max(activeRect.left - listRect.left, 3);
    const width = Math.max(activeRect.width, 0);
    list.style.setProperty("--pill-left", `${left}px`);
    list.style.setProperty("--pill-width", `${width}px`);
  };

  useLayoutEffect(() => {
    updateTabsPill();
    const handleResize = () => updateTabsPill();
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, [mode]);

  return (
    <div className="min-h-screen min-w-full bg-linear-to-br from-background via-background to-secondary/20">
      <div className="container mx-auto px-3 sm:px-4 py-4 sm:py-8 md:py-12 max-w-6xl app-content">
        <div className="app-hero">
          <div className="app-hero-logo-wrap">
            <img
              src="/ad-renaline-team.png"
              alt="Ad-renaline logo"
              className="app-hero-logo"
            />
          </div>
          <span className="app-hero-text">[AD]:RENALINE GENERATOR</span>
        </div>
        <div className="app-body">
        <div className="flex justify-center mb-4 sm:mb-6">
            <Tabs
              value={mode}
              onValueChange={(val) => setMode(val as MODE)}
              className="w-auto"
            >
            <TabsList
              ref={tabsListRef}
              className="bg-muted/50 h-9 sm:h-10 app-tabs-list"
            >
              <TabsTrigger
                value="default"
                className="cursor-pointer text-xs sm:text-sm px-3 sm:px-4"
                ref={defaultTabRef}
              >
                Обычный
              </TabsTrigger>
              <TabsTrigger
                value="stories"
                className="cursor-pointer text-xs sm:text-sm px-3 sm:px-4"
                ref={storiesTabRef}
              >
                Сториз
              </TabsTrigger>
            </TabsList>
          </Tabs>
        </div>
        <div className="flex flex-col lg:grid lg:grid-cols-[280px_1fr] xl:grid-cols-[320px_1fr] gap-3 sm:gap-4 lg:gap-6 app-main">
          <Card className="py-0 shadow-2xl border-border/50 overflow-hidden h-fit order-1 lg:order-none">
            <CardContent className="p-0">
              <div className="flex lg:hidden">
                {STEPS.map((step, index) => {
                  const Icon = step.icon;
                  const isActive = currentStep === step.id;
                  const isCompleted = currentStep > step.id;

                  return (
                    <div
                      key={step.id}
                      className={cn(
                        "flex-1 flex flex-col items-center gap-1.5 py-3 px-2 cursor-pointer transition-all duration-200 border-b-2",
                        isActive
                          ? "bg-primary/10 border-b-primary"
                          : isCompleted
                            ? "bg-muted/30 border-b-primary/50"
                            : "border-b-transparent",
                        index !== STEPS.length - 1 && "border-r border-border/30"
                      )}
                      onClick={() => {
                        if (step.id === 1) setCurrentStep(1);
                        else if (step.id === 2 && prompt.trim()) setCurrentStep(2);
                        else if (step.id === 3 && imgsUrls) setCurrentStep(3);
                      }}
                    >
                      <div
                        className={cn(
                          "flex items-center justify-center w-8 h-8 rounded-full shrink-0",
                          isActive
                            ? "bg-primary text-primary-foreground"
                            : isCompleted
                              ? "bg-primary/60 text-primary-foreground"
                              : "bg-muted text-muted-foreground"
                        )}
                      >
                        <Icon className="w-4 h-4" />
                      </div>
                      <span
                        className={cn(
                          "font-medium text-xs text-center",
                          isActive ? "text-foreground" : "text-muted-foreground"
                        )}
                      >
                        {step.title}
                      </span>
                    </div>
                  );
                })}
              </div>

              <div className="hidden lg:block">
                {STEPS.map((step, index) => {
                  const Icon = step.icon;
                  const isActive = currentStep === step.id;
                  const isCompleted = currentStep > step.id;

                  return (
                    <div
                      key={step.id}
                      className={cn(
                        "flex items-start gap-3 p-4 cursor-pointer transition-all duration-200 border-l-2",
                        isActive
                          ? "bg-primary/10 border-l-primary"
                          : isCompleted
                            ? "bg-muted/30 border-l-primary/50"
                            : "border-l-transparent hover:bg-muted/20",
                        index !== STEPS.length - 1 && "border-b border-border/30"
                      )}
                      onClick={() => {
                        if (step.id === 1) setCurrentStep(1);
                        else if (step.id === 2 && prompt.trim()) setCurrentStep(2);
                        else if (step.id === 3 && imgsUrls) setCurrentStep(3);
                      }}
                    >
                      <div
                        className={cn(
                          "flex items-center justify-center w-8 h-8 rounded-full shrink-0",
                          isActive
                            ? "bg-primary text-primary-foreground"
                            : isCompleted
                              ? "bg-primary/60 text-primary-foreground"
                              : "bg-muted text-muted-foreground"
                        )}
                      >
                        <Icon className="w-4 h-4" />
                      </div>
                      <div className="flex flex-col min-w-0">
                        <span
                          className={cn(
                            "font-medium text-sm",
                            isActive ? "text-foreground" : "text-muted-foreground"
                          )}
                        >
                          {step.title}
                        </span>
                        <span className="text-xs text-muted-foreground/70 truncate">
                          {step.description}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </CardContent>
          </Card>

          <Card className="py-0 shadow-2xl border-border/50 overflow-hidden order-2 lg:order-none">
            <CardContent className="p-3 sm:p-4 md:p-6">
              <div key={currentStep} className="step-panel">
                {currentStep === 1 && (
                  <div className="space-y-3 sm:space-y-4">
                    <div className="flex items-center gap-2 text-sm text-muted-foreground">
                      <Pencil className="w-4 h-4 shrink-0" />
                      <span>Описание</span>
                    </div>
                    <Textarea
                      placeholder="Опишите, что хотите создать..."
                      className="min-h-28 sm:min-h-32 text-sm resize-none"
                      value={prompt}
                      onChange={(e) => setPrompt(e.target.value)}
                    />

                    {/* Language selectors - only in default mode */}
                    <div
                      className={cn("language-panel", !isDefaultMode && "language-panel--hidden")}
                      aria-hidden={!isDefaultMode}
                    >
                      <div className="space-y-2">
                        <span className="text-xs text-muted-foreground">
                          Язык для каждого изображения:
                        </span>
                        <div className="flex flex-wrap gap-2">
                          {Array.from({ length: DEFAULT_IMAGE_COUNT }).map((_, index) => (
                            <div key={index} className="flex items-center gap-1.5">
                              <span className="text-xs text-muted-foreground/70 w-4">
                                {index + 1}.
                              </span>
                              <Select
                                value={languages[index]}
                                onValueChange={(val) =>
                                  handleLanguageChange(index, val as LahguagesOR)
                                }
                              >
                                <SelectTrigger className="h-8 w-auto min-w-[110px] px-3 text-xs bg-muted/60 border-border/40">
                                  <SelectValue />
                                </SelectTrigger>
                                <SelectContent>
                                  {Object.entries(LANGUAGES).map(([key, value]) => (
                                    <SelectItem
                                      key={key}
                                      value={key}
                                      className="text-xs py-2 cursor-pointer"
                                    >
                                      {value}
                                    </SelectItem>
                                  ))}
                                </SelectContent>
                              </Select>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  </div>
                )}

                {currentStep === 2 && (
                  <div className="space-y-3 sm:space-y-4">
                    <div className="flex items-center gap-2 text-sm text-muted-foreground">
                      <Palette className="w-4 h-4 shrink-0" />
                      <span>Выберите стиль</span>
                    </div>
                    <div className="grid grid-cols-1 xs:grid-cols-2 sm:grid-cols-3 gap-2 sm:gap-3">
                      {Object.entries(PROMPT_STYLES).map(([key, value]) => (
                        <div
                          key={key}
                          className={cn(
                            "p-3 sm:p-4 rounded-lg border-2 cursor-pointer transition-all duration-200 text-center active:scale-[0.98]",
                            promptStyle === key
                              ? "border-primary bg-primary/10"
                              : "border-border/50 hover:border-primary/50 hover:bg-muted/30"
                          )}
                          onClick={() => setPromptStyle(key as PromptStyle)}
                        >
                          <span className="text-sm font-medium capitalize">
                            {value}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {currentStep === 3 && (
                  <div className="space-y-3 sm:space-y-4">
                    <div className="flex items-center gap-2 text-sm text-muted-foreground">
                      <ImageIcon className="w-4 h-4 shrink-0" />
                      <span>Сгенерированные изображения</span>
                    </div>

                    {isLoading ? (
                      <div className="flex justify-center items-center min-h-40 sm:min-h-48 animate-pulse-blur rounded-xl">
                        <HashLoader size={40} />
                      </div>
                    ) : imgsUrls && imgsUrls.length > 0 ? (
                      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 sm:gap-3">
                        {imgsUrls.map((url, index) => (
                          <div
                            key={index}
                            className={cn(
                              "relative group rounded-lg overflow-hidden cursor-pointer aspect-square sm:aspect-[4/3] transition-all duration-200 active:scale-[0.98]",
                              selectedImageIdx === index
                                ? "ring-2 ring-primary ring-offset-1 sm:ring-offset-2 ring-offset-background"
                                : "border border-border/50"
                            )}
                            onClick={() => handleImageSelect(index)}
                          >
                            <img
                              className="w-full h-full object-cover transition-transform duration-300 group-hover:scale-105"
                              src={buildUrl(url)}
                              alt=""
                            />
                            <div className="absolute inset-0 bg-black/0 group-hover:bg-black/20 transition-colors duration-300" />
                            {/* Action buttons - always visible on mobile, hover on desktop */}
                            <div className="absolute bottom-1.5 right-1.5 sm:bottom-2 sm:right-2 flex gap-1 opacity-100 sm:opacity-0 sm:group-hover:opacity-100 transition-opacity duration-300">
                              <Button
                                variant="secondary"
                                size="icon"
                                className="h-7 w-7 sm:h-8 sm:w-8 cursor-pointer bg-background/80 backdrop-blur-sm active:scale-95"
                                onClick={(e) => {
                                  e.stopPropagation();
                                  handleImageClick(url);
                                }}
                              >
                                <Eye className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
                              </Button>
                              <Button
                                variant="secondary"
                                size="icon"
                                className="h-7 w-7 sm:h-8 sm:w-8 cursor-pointer bg-background/80 backdrop-blur-sm active:scale-95"
                                onClick={(e) => {
                                  e.stopPropagation();
                                  downloadImage(url, index);
                                }}
                              >
                                <Download className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
                              </Button>
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="flex justify-center items-center min-h-40 sm:min-h-48 rounded-lg border-2 border-dashed border-border/40 bg-muted/20">
                        <p className="text-xs sm:text-sm text-muted-foreground/70 text-center px-3">
                          Ваши изображения появятся здесь
                        </p>
                      </div>
                    )}

                  {isDefaultMode && imgsUrls && imgsUrls.length > 0 && !isLoading && (
                    <div className="space-y-2 pt-2">
                      <div className="flex items-center gap-2 text-xs text-muted-foreground">
                        <Sparkles className="w-3.5 h-3.5 shrink-0" />
                        <span>Промпт для улучшения</span>
                      </div>
                      <Textarea
                        placeholder="Например: добавить света, повысить контраст, сменить настроение..."
                        className="min-h-20 text-xs resize-none"
                        value={upgradePrompt}
                        onChange={(e) => setUpgradePrompt(e.target.value)}
                      />
                      <div className="flex justify-center">
                        <GenerateButton
                          onClick={() =>
                            handleGenerate({
                              upgrade: true,
                              promptOverride: upgradePrompt || prompt,
                            })
                          }
                          disabled={isLoading}
                          className="text-xs sm:text-sm w-full sm:w-auto"
                        >
                          <Sparkles className="w-4 h-4" />
                          Улучшить
                        </GenerateButton>
                      </div>
                    </div>
                  )}
                  </div>
                )}
              </div>

              <div className="flex justify-between items-center gap-3 mt-4 sm:mt-6 pt-3 sm:pt-4 border-t border-border/30">
                <Button
                  variant="outline"
                  onClick={handlePrevStep}
                  disabled={currentStep === 1}
                  className="cursor-pointer h-9 sm:h-10 text-xs sm:text-sm px-3 sm:px-4 active:scale-[0.98]"
                >
                  <ArrowLeft className="w-4 h-4 mr-1.5 sm:mr-2" />
                  Назад
                </Button>

                {currentStep === 3 ? (
                  <Button
                    variant="outline"
                    onClick={handleReset}
                    className="cursor-pointer h-9 sm:h-10 text-xs sm:text-sm px-3 sm:px-4 active:scale-[0.98]"
                  >
                    Создать новое
                  </Button>
                ) : (
                  <GenerateButton
                    onClick={handleNextStep}
                    disabled={!canGoNext() || isLoading}
                    className="text-xs sm:text-sm h-9 sm:h-10 px-3 sm:px-4"
                  >
                    {isLoading ? (
                      <>
                        <Spinner className="w-4 h-4" />
                        <span className="hidden xs:inline">Генерация...</span>
                        <span className="xs:hidden">...</span>
                      </>
                    ) : currentStep === 2 ? (
                      <>
                        <Sparkles className="w-4 h-4" />
                        <span className="hidden xs:inline">Сгенерировать</span>
                        <span className="xs:hidden">Старт</span>
                      </>
                    ) : (
                      <>
                        Далее
                        <ArrowRight className="w-4 h-4 ml-1.5 sm:ml-2" />
                      </>
                    )}
                  </GenerateButton>
                )}
              </div>
            </CardContent>
          </Card>
        </div>
        </div>
      </div>

      {selectedPreviewImage && (
        <Dialog
          open={isOpenDialog}
          modal={false}
          onOpenChange={setIsOpenDialog}
        >
          <DialogContent
            showCloseButton={false}
            className="preview-dialog-frame data-[state=open]:animate-none data-[state=closed]:animate-none !inset-0 !top-0 !left-0 !translate-x-0 !translate-y-0 !w-screen !h-screen !max-w-none !p-0 !border-0 !bg-transparent !shadow-none"
          >
            <div className="preview-dialog-panel">
              <DialogClose className="preview-dialog-close">
                <XIcon className="w-4 h-4" />
                <span className="sr-only">Close</span>
              </DialogClose>
              <img
                className="w-full h-auto max-h-[85vh] object-contain rounded-md"
                src={buildUrl(selectedPreviewImage)}
                alt=""
              />
            </div>
          </DialogContent>
        </Dialog>
      )}
    </div>
  );
};
