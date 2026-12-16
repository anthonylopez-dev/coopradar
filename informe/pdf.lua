-- Ajustes del PDF que no se pueden hacer solo con LaTeX, para que se vea como la web.
if not quarto.doc.is_format("pdf") then
  return {}
end

-- Separadores (* * *): tres puntos centrados.
function HorizontalRule()
  return pandoc.RawBlock("latex", "\\separador")
end

-- Encabezados de tabla en mayúsculas pequeñas y grises.
function Table(tabla)
  for _, fila in ipairs(tabla.head.rows) do
    for _, celda in ipairs(fila.cells) do
      for _, bloque in ipairs(celda.contents) do
        if bloque.t == "Plain" or bloque.t == "Para" then
          bloque.content:insert(1, pandoc.RawInline("latex", "\\etiquetatabla{"))
          bloque.content:insert(pandoc.RawInline("latex", "}"))
        end
      end
    end
  end
  return tabla
end
