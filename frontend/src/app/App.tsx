import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import {
  Loader2,
  Sparkles,
  Download,
  Layers,
  Languages,
  Layout,
  Send,
  Wand2,
  History,
} from "lucide-react";

export default function AdvancedAdGenerator() {
  const [isLoading, setIsLoading] = useState(false);
  const [mode, setMode] = useState("single"); // single, series, lang
  const [items, setItems] = useState<any[]>([]);

  const handleGenerate = () => {
    setIsLoading(true);
    // Имитация логики генерации в зависимости от режима
    setTimeout(() => {
      const mockData = mode === "series" ? Array(5).fill(0) : Array(3).fill(0);
      setItems(mockData);
      setIsLoading(false);
    }, 1500);
  };

  return (
    <div className="flex h-screen bg-slate-50/50 dark:bg-zinc-950">
      {/* Main Content */}
      <main className="flex-1 flex flex-col overflow-hidden">
        {/* Top Navigation */}
        <header className="h-16 border-b bg-white px-8 flex items-center justify-between">
          <Tabs value={mode} onValueChange={setMode} className="w-100">
            <TabsList className="grid w-full grid-cols-3">
              <TabsTrigger value="single">Баннер</TabsTrigger>
              <TabsTrigger value="series">Серия/Сторис</TabsTrigger>
              <TabsTrigger value="lang">Языки</TabsTrigger>
            </TabsList>
          </Tabs>

          <Button variant="ghost" size="sm">
            Аккаунт
          </Button>
        </header>

        {/* Workspace */}
        <div className="flex-1 overflow-y-auto p-8">
          <div className="max-w-5xl mx-auto space-y-8">
            {/* Grid Results */}
            <div
              className={`grid gap-6 ${
                mode === "series"
                  ? "grid-cols-2 lg:grid-cols-5"
                  : "grid-cols-1 md:grid-cols-3"
              }`}
            >
              {isLoading ? (
                Array(mode === "series" ? 5 : 3)
                  .fill(0)
                  .map((_, i) => (
                    <Skeleton
                      key={i}
                      className={`${
                        mode === "series" ? "aspect-9/16" : "aspect-square"
                      } rounded-2xl`}
                    />
                  ))
              ) : items.length > 0 ? (
                items.map((_, i) => (
                  <div key={i} className="group relative">
                    <Card className="overflow-hidden border-none shadow-lg transition-transform hover:scale-[1.02]">
                      <div
                        className={`${
                          mode === "series" ? "aspect-9/16" : "aspect-square"
                        } bg-linear-to-br from-indigo-100 to-purple-100 flex items-center justify-center relative`}
                      >
                        <img
                          src={`https://picsum.photos/seed/${
                            i + Math.random()
                          }/400/600`}
                          className="object-cover w-full h-full opacity-90"
                          alt="Generated"
                        />
                        <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center gap-2">
                          <Button size="icon" variant="secondary">
                            <Download size={18} />
                          </Button>
                        </div>
                      </div>
                    </Card>
                    <div className="mt-2 flex justify-between items-center px-1">
                      <span className="text-xs font-medium text-muted-foreground">
                        Вариант {i + 1}
                      </span>
                      {mode === "lang" && <Badge variant="outline">Eng</Badge>}
                    </div>
                  </div>
                ))
              ) : (
                <div className="col-span-full py-32 text-center border-2 border-dashed rounded-3xl bg-white/50">
                  <Sparkles className="mx-auto h-12 w-12 text-primary/20 mb-4" />
                  <h3 className="text-xl font-semibold">Готовы начать?</h3>
                  <p className="text-muted-foreground">
                    Опишите вашу идею в поле ниже
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Input Area - Floating Bar */}
        <div className="p-8 bg-linear-to-t from-white via-white to-transparent">
          <div className="max-w-4xl mx-auto relative">
            <Card className="shadow-2xl border-primary/20 overflow-hidden">
              <div className="flex items-end p-2 gap-2">
                <div className="flex-1 flex flex-col gap-2 p-2">
                  {mode === "lang" && (
                    <div className="flex gap-2 mb-1">
                      <Badge
                        variant="secondary"
                        className="gap-1 cursor-pointer"
                      >
                        <Languages size={12} /> RU
                      </Badge>
                      <Badge variant="outline" className="gap-1 cursor-pointer">
                        EN
                      </Badge>
                      <Badge variant="outline" className="gap-1 cursor-pointer">
                        ES
                      </Badge>
                    </div>
                  )}
                  <Textarea
                    placeholder={
                      items.length > 0
                        ? "Напишите правку (например: 'Сделай текст крупнее' или 'Больше неона')..."
                        : "Опишите товар и целевую аудиторию..."
                    }
                    className="border-none focus-visible:ring-0 resize-none min-h-[60px] text-base"
                    value={undefined}
                  />
                </div>
                <div className="pb-2 pr-2">
                  <Button
                    size="lg"
                    className="rounded-xl px-6 shadow-lg shadow-primary/20"
                    onClick={handleGenerate}
                    disabled={isLoading}
                  >
                    {isLoading ? (
                      <Loader2 className="animate-spin" />
                    ) : (
                      <Send size={18} className="mr-2" />
                    )}
                    {items.length > 0 ? "Применить" : "Создать"}
                  </Button>
                </div>
              </div>
            </Card>
            <p className="text-[10px] text-center mt-3 text-muted-foreground uppercase tracking-widest">
              AI может ошибаться. Проверяйте текст перед публикацией.
            </p>
          </div>
        </div>
      </main>
    </div>
  );
}
