# Load in SketchUp's Ruby console. Call FloorplanFurnishing.build in an empty model.
require 'sketchup.rb'
require 'json'
module FloorplanFurnishing
  def self.build(source, destination)
    raise 'Choose a new .skp path' if File.exist?(destination) || File.extname(destination).downcase != '.skp'
    model = Sketchup.active_model
    raise 'Use an empty model in a new SketchUp window' unless model.entities.length.zero?
    data = JSON.parse(File.read(source, encoding: 'UTF-8'))
    raise 'Expected mm solids' unless data['units'] == 'mm' && !data['solids'].empty?
    groups = {}
    model.start_operation('Create furnished floor plan', true)
    begin
      data['solids'].each do |s|
        path, _, name = s['id'].rpartition('/')
        parent = groups[path] ||= model.entities.add_group
        parent.name = path
        group = parent.entities.add_group
        group.name = name
        group.set_attribute('Floorplan', 'id', s['id'])
        zs = s.fetch('base_z_mm', Array.new(s['polygon'].length, s['z']))
        bottom = s['polygon'].each_with_index.map { |(x,y),i| [x.mm,y.mm,zs[i].mm] }
        top = bottom.map { |x,y,z| [x,y,z+s['height'].mm] }
        loops = [bottom.reverse, top]
        bottom.each_index do |i|
          j = (i+1) % bottom.length
          loops << [bottom[i],bottom[j],top[j],top[i]]
        end
        loops.each do |points|
          raise "Invalid profile #{s['id']}" unless group.entities.add_face(points)
        end
      end
    rescue StandardError
      model.abort_operation
      raise
    end
    model.commit_operation
    raise 'Save failed' unless model.save(destination)
    destination
  end
end
